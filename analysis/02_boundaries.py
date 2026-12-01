"""Local authority boundaries (ONS Open Geography Portal, December 2024, ultra generalised)."""
import json

import requests

from common import DATA, HEADERS

SERVICES = [
    "Local_Authority_Districts_December_2024_Boundaries_UK_BUC",
    "LAD_DEC_24_UK_BUC",
    "Local_Authority_Districts_December_2023_Boundaries_UK_BUC",
]
BASE = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{}/FeatureServer/0/query"


def fetch():
    for service in SERVICES:
        try:
            r = requests.get(
                BASE.format(service),
                params={"where": "1=1", "outFields": "*", "outSR": "4326", "f": "geojson"},
                headers=HEADERS, timeout=120,
            )
            r.raise_for_status()
            gj = r.json()
            if gj.get("features"):
                print(f"boundaries from {service}: {len(gj['features'])} features")
                return gj
            print(f"{service}: no features, response keys {list(gj)[:5]}")
        except Exception as e:  # try the next candidate
            print(f"{service} failed: {e}")
    raise SystemExit("no boundary service worked")


def subset(gj, prefix):
    feats = []
    for f in gj["features"]:
        props = f["properties"]
        code_key = next(k for k in props if k.upper().startswith("LAD") and k.upper().endswith("CD"))
        name_key = next(k for k in props if k.upper().startswith("LAD") and k.upper().endswith("NM"))
        code = props[code_key]
        if code.startswith(prefix):
            feats.append({"type": "Feature", "geometry": f["geometry"],
                          "properties": {"code": code, "name": props[name_key]}})
    return {"type": "FeatureCollection", "features": feats}


def round_coords(obj, nd=4):
    if isinstance(obj, list):
        return [round_coords(o, nd) for o in obj]
    if isinstance(obj, float):
        return round(obj, nd)
    return obj


def ring_area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2


def rewind_polygon(rings):
    """d3 (used by Vega-Lite) wants clockwise outer rings; GeoJSON from ArcGIS is the opposite."""
    out = []
    for i, ring in enumerate(rings):
        clockwise = ring_area(ring) < 0
        want_clockwise = i == 0
        out.append(ring if clockwise == want_clockwise else ring[::-1])
    return out


def rewind(geom):
    if geom["type"] == "Polygon":
        geom["coordinates"] = rewind_polygon(geom["coordinates"])
    elif geom["type"] == "MultiPolygon":
        geom["coordinates"] = [rewind_polygon(p) for p in geom["coordinates"]]
    return geom


def main():
    gj = fetch()
    for f in gj["features"]:
        f["geometry"]["coordinates"] = round_coords(f["geometry"]["coordinates"])
        rewind(f["geometry"])
    for prefix, name in [("W06", "wales_las"), ("E09", "london_boroughs")]:
        out = subset(gj, prefix)
        path = DATA / "geo" / f"{name}.geojson"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, separators=(",", ":")))
        print(f"{name}: {len(out['features'])} areas, {path.stat().st_size/1e3:.0f} kB")


if __name__ == "__main__":
    main()
