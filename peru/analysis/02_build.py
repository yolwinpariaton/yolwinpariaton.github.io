"""Turn INEI's published tables into small JSON files for the 'Lethal violence in Peru' page.

Inputs (downloaded by 01_fetch_raw.py into peru/raw/):
  - INEI, Muertes violentas asociadas a hechos delictivos dolosos 2022-2024 (Excel annex and PDF)
  - INEI, Homicidios en el Peru, contandolos uno a uno 2019 y 2020 (PDF)
  - INEI, Victimizacion en el Peru 2025 (PDF, ENAPRES survey tables)
  - INEI, Estadisticas de la Criminalidad, primer semestre 2025 (PDF, Ministerio Publico extortion data)
  - District boundaries: github.com/juaneladio/peru-geojson
"""
import json
import os
import re
import unicodedata
from pathlib import Path

import openpyxl
import pdfplumber
import requests

RAW = Path(os.environ.get("RAW_DIR", "peru/raw"))
OUT = Path("peru/data")
OUT.mkdir(parents=True, exist_ok=True)

DEPTS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho",
    "06": "Cajamarca", "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco",
    "11": "Ica", "12": "Junín", "13": "La Libertad", "14": "Lambayeque", "15": "Lima",
    "16": "Loreto", "17": "Madre de Dios", "18": "Moquegua", "19": "Pasco", "20": "Piura",
    "21": "Puno", "22": "San Martín", "23": "Tacna", "24": "Tumbes", "25": "Ucayali",
}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\d/|[^a-z ]", " ", s)
    s = s.replace("prov const del", "").replace("provincia constitucional del", "")
    return re.sub(r"\s+", " ", s).strip()


DEPT_BY_NAME = {norm(v): k for k, v in DEPTS.items()}


def num(s):
    s = str(s).strip().replace(" ", "")
    s = re.sub(r"[a-zA-Z/*]+$", "", s)
    return float(s.replace(",", "."))


def dump(obj, name):
    path = OUT / name
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
    print(f"wrote {path} ({path.stat().st_size / 1e3:.1f} kB)")


# ---------------------------------------------------------------- homicides (Excel annex)
wb = openpyxl.load_workbook(RAW / "muertes_violentas_2022_2024_1.xlsx", read_only=True, data_only=True)


def sheet_rows(name):
    return [r for r in wb[name].iter_rows(values_only=True)]


# C.1 department deaths and rates
dept = []
for r in sheet_rows("C.1"):
    if not r or r[0] is None or not isinstance(r[1], (int, float)):
        continue
    name = str(r[0]).strip()
    key = norm(name)
    row = {"name": re.sub(r"\s*\d/$", "", name), "deaths": {"2022": r[1], "2023": r[2], "2024": r[3]},
           "rate": {"2022": round(r[4], 1), "2023": round(r[5], 1), "2024": round(r[6], 1)}}
    if key in DEPT_BY_NAME:
        row["code"] = DEPT_BY_NAME[key]
    elif "callao" in key:
        row["code"] = "07"
    dept.append(row)
print("departments:", len(dept))

# C.14 deaths by district
districts, prov_name = [], {}
for r in sheet_rows("C.14"):
    u = str(r[0]).strip() if r and r[0] is not None else ""
    if re.fullmatch(r"\d{4}00", u) and not u.endswith("0000"):
        prov_name[u[:4]] = next((str(c).strip() for c in r[1:4] if isinstance(c, str)), "")
    if re.fullmatch(r"\d{6}", u) and not u.endswith("00"):
        name = next((str(c).strip() for c in reversed(r[1:4]) if isinstance(c, str)), "")
        districts.append({"ubigeo": u, "dept": DEPTS.get(u[:2], ""), "prov": prov_name.get(u[:4], ""), "name": name,
                          "d2022": r[4] or 0, "d2023": r[5] or 0, "d2024": r[6] or 0})
total_2024 = sum(d["d2024"] for d in districts)
print("districts with deaths:", len(districts), "total 2024:", total_2024)

# C.15 rates for provinces with enough deaths
provinces = []
for r in sheet_rows("C.15"):
    u = str(r[0]).strip() if r and r[0] is not None else ""
    if re.fullmatch(r"\d{4}00", u) and not u.endswith("0000"):
        provinces.append({"ubigeo": u, "dept": DEPTS.get(u[:2], ""), "name": next((str(c).strip() for c in reversed(r[1:3]) if isinstance(c, str)), ""),
                          "r2022": round(r[3], 1), "r2023": round(r[4], 1), "r2024": round(r[5], 1)})
print("provinces with rates:", len(provinces))


def national_shares(sheet):
    """Header row 5 has labels; row 'Total' has the national distribution for 2022-2024."""
    rows = sheet_rows(sheet)
    head = next(r for r in rows[3:7] if r and sum(1 for c in r if isinstance(c, str)) > 4)
    tot = next(r for r in rows if r and str(r[0]).strip() == "Total")
    out, year_i, years = [], -1, ["2022", "2023", "2024"]
    for label, val in zip(head[1:], tot[1:]):
        if label is None or val is None:
            continue
        label = str(label).strip()
        if label == "Total":
            year_i += 1
            continue
        if 0 <= year_i < 3:
            out.append({"year": years[year_i], "category": label, "pct": round(float(val), 1)})
    return out


profile = {k: national_shares(s) for k, s in
           [("weapon", "C.8"), ("place", "C.6"), ("type", "C.5"), ("age", "C.3"), ("hour", "C.11"), ("sex", "C.2")]}

# ---------------------------------------------------------------- national series (PDFs)
series = []
with pdfplumber.open(RAW / "homicidios_2019_2020.pdf") as pdf:
    for p in pdf.pages[30:50]:
        for line in (p.extract_text() or "").split("\n"):
            m = re.match(r"^\s*(201[1-8])\s+(\d[\d ]*\d)\s+(\d{2} \d{3} \d{3})\s+(\d+,\d)\s*$", line)
            if m:
                series.append({"year": int(m[1]), "deaths": int(m[2].replace(" ", "")), "rate": num(m[4]), "method": "2011-2018 series"})
with pdfplumber.open(RAW / "muertes_violentas_2022_2024_0.pdf") as pdf:
    for p in pdf.pages[15:22]:
        for line in (p.extract_text() or "").split("\n"):
            m = re.match(r"^\s*(20(?:19|2[0-4]))\s+(\d[\d ]*\d)\s+(\d{2} \d{3} \d{3})\s+(-|-?\d+,\d)\s+(\d+,\d)\s*$", line)
            if m:
                series.append({"year": int(m[1]), "deaths": int(m[2].replace(" ", "")), "rate": num(m[5]), "method": "revised series from 2019"})
series = sorted({s["year"]: s for s in series}.values(), key=lambda s: s["year"])
# 2025: preliminary national rate announced by INEI (January 2026), no department detail yet
series.append({"year": 2025, "deaths": None, "rate": 10.7, "method": "preliminary"})
print("national series:", [(s["year"], s["rate"]) for s in series])

# ---------------------------------------------------------------- victimisation (ENAPRES report)
YEARS = [str(y) for y in range(2015, 2026)]
row_re = re.compile(r"^(?P<name>[A-Za-zÁÉÍÓÚÑáéíóúñ .()/0-9-]+?)\s+(?P<vals>(?:[\d,]+(?: a/)?\s+){10}[\d,]+(?: a/)?)\s+(?P<chg>-?[\d,]+\**)\s*$")


def parse_block(text, start_pat, stop_pat=None):
    lines = text.split("\n")
    out, on = {}, False
    for line in lines:
        if re.search(start_pat, line):
            on = True
            continue
        if on and stop_pat and re.search(stop_pat, line):
            break
        if on:
            m = row_re.match(line.strip())
            if m:
                vals = [num(v) for v in re.findall(r"[\d,]+", m["vals"].replace(" a/", ""))]
                if len(vals) == 11:
                    out[m["name"].strip()] = dict(zip(YEARS, vals))
    return out


with pdfplumber.open(RAW / "victimizacion_2025.pdf") as pdf:
    pages = [p.extract_text() or "" for p in pdf.pages]


def find_page(pattern):
    for i, t in enumerate(pages):
        if re.search(pattern, t):
            return i
    raise SystemExit(f"page not found: {pattern}")


i = find_page(r"Cuadro N° 1\.1\s*\n")
scope = parse_block(pages[i], r"^\(Porcentaje\)", r"^Nota")
i = find_page(r"Cuadro N° 1\.2\s*\n")
vict_dept_raw = parse_block(pages[i] + "\n" + pages[i + 1], r"departamento porcentuales|\(2025 - 2024\)", r"^Nota|^1/")
i = find_page(r"MOTIVO DE LA NO DENUNCIA, 2015")
reasons_raw = parse_block(pages[i], r"^Nacional urbano$", r"^Principales ciudades")
i = find_page(r"Cuadro Nº 3\.1\s*\n")
perception = parse_block(pages[i], r"^\(2025 - 2024\)|porcentuales", r"^Nota")

vict_dept = []
for name, vals in vict_dept_raw.items():
    key = norm(name)
    code = DEPT_BY_NAME.get(key) or ("07" if "callao" in key else None)
    if name.startswith("Lima") and "Metropolitana" not in name:
        code, name = "15R", "Región Lima"
    if "Metropolitana" in name:
        code = "15M"
    vict_dept.append({"name": re.sub(r"\s*\d/$", "", name), "code": code, **{f"v{y}": vals[y] for y in YEARS}})
print("victimisation rows:", len(vict_dept), "scopes:", list(scope)[:4], "reasons:", list(reasons_raw))

# ---------------------------------------------------------------- extortion (Ministerio Publico, via INEI)
with pdfplumber.open(RAW / "registros_i_sem_2025.pdf") as pdf:
    ext_pages = [p.extract_text() or "" for p in pdf.pages[:14]]

t = next(t for t in ext_pages if "Gráfico N°1.1" in t)
# The chart labels in the PDF run together, so the semester values are typed from the report
# (Gráfico N° 1.1) and checked against the text here.
known = {"2021-I": 1640, "2021-II": 2479, "2022-I": 4216, "2022-II": 7426, "2023-I": 8866,
         "2023-II": 12381, "2024-I": 11004, "2024-II": 10742, "2025-I": 14206}
flat = t.replace(" ", "")
assert all(str(v) in flat for v in known.values()), "extortion semester values not found in report"
order = list(known)
ext_sem = [{"semester": s, "complaints": known[s]} for s in order]

t = next(t for t in ext_pages if "Tasa de denuncias de extorsión, según departamento" in t)
ext_dept = []
for line in t.split("\n"):
    m = re.match(r"^(La Libertad|Prov\. Const\. del Callao|Madre de Dios|San Martín|[A-ZÁÉÍÓÚ][a-záéíóúñ]+)\s+(\d+,\d)\s+(\d+,\d)(?:\s+-?\d+,\d)?$", line.strip())
    if m:
        key = norm(m[1])
        code = DEPT_BY_NAME.get(key) or ("07" if "callao" in key else None)
        ext_dept.append({"name": m[1], "code": code, "rate_2024h1": num(m[2]), "rate_2025h1": num(m[3])})
print("extortion departments:", len(ext_dept))

t = "\n".join(x for x in ext_pages if "según distritos de Lima Metropolitana" in x or "Gráfico N°1.8" in x)
lima_ext = []
for line in t.split("\n"):
    m = re.match(r"^([A-Za-zÁÉÍÓÚÑáéíóúñ ]+?)\s+(\d+,\d)\s+(\d+,\d)\s+(-?\d+,\d)$", line.strip())
    if m:
        lima_ext.append({"name": m[1].strip(), "rate_2024h1": num(m[2]), "rate_2025h1": num(m[3])})
print("Lima districts with extortion rates:", len(lima_ext))

# ---------------------------------------------------------------- boundaries
GEO = "https://raw.githubusercontent.com/juaneladio/peru-geojson/master/"
def load_geo(name):
    local = RAW / name
    if local.exists():
        return json.loads(local.read_text())
    return requests.get(GEO + name, timeout=120).json()


dist_gj = load_geo("peru_distrital_simple.geojson")
dep_gj = load_geo("peru_departamental_simple.geojson")


def rnd(o, nd=3):
    if isinstance(o, list):
        return [rnd(x, nd) for x in o]
    return round(o, nd) if isinstance(o, float) else o


def ring_area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2


def rewind(geom):
    """d3 wants clockwise outer rings."""
    def fix(rings):
        return [r if (ring_area(r) < 0) == (i == 0) else r[::-1] for i, r in enumerate(rings)]
    if geom["type"] == "Polygon":
        geom["coordinates"] = fix(geom["coordinates"])
    else:
        geom["coordinates"] = [fix(p) for p in geom["coordinates"]]
    return geom


def centroid(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    best = max(polys, key=lambda p: abs(ring_area(p[0])))[0]
    a = ring_area(best)
    cx = sum((x1 + x2) * (x1 * y2 - x2 * y1) for (x1, y1), (x2, y2) in zip(best, best[1:] + best[:1])) / (6 * a)
    cy = sum((y1 + y2) * (x1 * y2 - x2 * y1) for (x1, y1), (x2, y2) in zip(best, best[1:] + best[:1])) / (6 * a)
    return round(cx, 4), round(cy, 4)


cent = {}
lima_feats = []
for f in dist_gj["features"]:
    p = f["properties"]
    if not f.get("geometry"):
        continue
    cent[p["IDDIST"]] = centroid(f["geometry"])
    if p["IDPROV"] in ("1501", "0701"):
        g = rewind({"type": f["geometry"]["type"], "coordinates": rnd(f["geometry"]["coordinates"], 4)})
        name, key = p["NOMBDIST"].title(), norm(p["NOMBDIST"])
        if key == "magdalena vieja":  # official name since 1940s is Pueblo Libre
            name, key = "Pueblo Libre", "pueblo libre"
        lima_feats.append({"type": "Feature", "geometry": g,
                           "properties": {"ubigeo": p["IDDIST"], "name": name, "key": key}})
dep_feats = []
for f in dep_gj["features"]:
    p = f["properties"]
    g = rewind({"type": f["geometry"]["type"], "coordinates": rnd(f["geometry"]["coordinates"], 3)})
    dep_feats.append({"type": "Feature", "geometry": g, "properties": {"code": p["FIRST_IDDP"], "name": DEPTS[p["FIRST_IDDP"]]}})
dump({"type": "FeatureCollection", "features": dep_feats}, "geo_departments.json")
dump({"type": "FeatureCollection", "features": lima_feats}, "geo_lima_callao.json")

missing = 0
for d in districts:
    c = cent.get(d["ubigeo"])
    if c:
        d["lon"], d["lat"] = c
    else:
        missing += 1
print(f"districts without a boundary match (created after the boundary file): {missing}")

lima_keys = {norm(f["properties"]["name"]) for f in lima_feats}
for d in lima_ext:
    k = norm(d["name"])
    d["key"] = k if k in lima_keys else next((g for g in lima_keys if g.startswith(k) or k.startswith(g)), k)
print("Lima extortion names not matched:", [d["name"] for d in lima_ext if d["key"] not in lima_keys])

# ---------------------------------------------------------------- summary numbers used in the text
ranked = sorted(districts, key=lambda d: -d["d2024"])
cum, n_half = 0, 0
for d in ranked:
    cum += d["d2024"]
    n_half += 1
    if cum >= total_2024 / 2:
        break
lima_metro = sum(d["d2024"] for d in districts if d["ubigeo"].startswith("1501"))
callao = sum(d["d2024"] for d in districts if d["ubigeo"].startswith("0701"))
summary = {
    "total_2024": total_2024,
    "districts_with_deaths_2024": sum(1 for d in districts if d["d2024"] > 0),
    "districts_half_of_deaths_2024": n_half,
    "lima_callao_share_2024": round(100 * (lima_metro + callao) / total_2024, 1),
    "top10_districts_2024": [(d["name"], d["prov"], d["d2024"]) for d in ranked[:10]],
    "districts_missing_boundary": missing,
}
print(json.dumps(summary, ensure_ascii=False, indent=1))

# cumulative concentration curve
curve, cum = [], 0
for i, d in enumerate(ranked, 1):
    cum += d["d2024"]
    if d["d2024"] == 0:
        break
    curve.append({"n": i, "share": round(100 * cum / total_2024, 2)})

dump({"national": series, "departments": dept, "provinces": provinces, "profile": profile,
      "summary": summary, "concentration": curve}, "homicides.json")
dump(districts, "homicides_districts.json")
dump({"scope": scope, "departments": vict_dept, "reasons": reasons_raw, "perception": perception}, "victimisation.json")
dump({"semesters": ext_sem, "departments": ext_dept, "lima_districts": lima_ext}, "extortion.json")
