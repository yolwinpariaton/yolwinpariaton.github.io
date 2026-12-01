"""Feasibility check: which Peruvian data sources can GitHub Actions reach?"""
import json
import subprocess

import requests

H = {"User-Agent": "Mozilla/5.0 (research pipeline; github.com/yolwinpariaton)"}


def get(url, **kw):
    try:
        r = requests.get(url, headers=H, timeout=60, **kw)
        return r
    except Exception as e:
        print(f"  FAIL {url}: {e}")
        return None


def head_bytes(url, n=600):
    try:
        with requests.get(url, headers=H, timeout=90, stream=True) as r:
            chunk = next(r.iter_content(n), b"")
            print(f"  {r.status_code} {r.headers.get('content-type')} len={r.headers.get('content-length')} {url}")
            print("   first bytes:", chunk[:n].decode("latin-1", "replace").replace("\n", " | ")[:500])
    except Exception as e:
        print(f"  FAIL {url}: {e}")


print("== reachability")
for u in ["https://www.datosabiertos.gob.pe", "https://www.inei.gob.pe", "https://proyectos.inei.gob.pe/microdatos/",
          "https://www.minsa.gob.pe/reunis/", "https://cloud.minsa.gob.pe", "https://www.gob.pe"]:
    r = get(u)
    print(f"  {r.status_code if r is not None else 'ERR'} {u}")

print("== CKAN search")
for q in ["sinadef", "fallecidos", "defunciones", "poblacion distrito", "poblacion estimada"]:
    r = get("https://www.datosabiertos.gob.pe/api/3/action/package_search", params={"q": q, "rows": 8})
    if r is None:
        continue
    print(f"-- q={q} status {r.status_code}")
    try:
        res = r.json()["result"]["results"]
    except Exception:
        print("   not json:", r.text[:300])
        continue
    for p in res:
        print(f"   * {p.get('title')} | org={p.get('organization', {}).get('title') if p.get('organization') else ''} | modified={p.get('metadata_modified')}")
        for res_ in p.get("resources", [])[:4]:
            print(f"       - {res_.get('name')} [{res_.get('format')}] {res_.get('url')}")

print("== try first resources of SINADEF datasets")
r = get("https://www.datosabiertos.gob.pe/api/3/action/package_search", params={"q": "sinadef", "rows": 5})
if r is not None and r.ok:
    for p in r.json()["result"]["results"]:
        for res_ in p.get("resources", [])[:3]:
            if res_.get("url"):
                head_bytes(res_["url"])

print("== boundaries")
for u in ["https://raw.githubusercontent.com/juaneladio/peru-geojson/master/peru_distrital_simple.geojson",
          "https://raw.githubusercontent.com/juaneladio/peru-geojson/master/peru_departamental_simple.geojson"]:
    r = get(u)
    if r is not None and r.ok:
        gj = r.json()
        print(f"  OK {u} features={len(gj['features'])} props={list(gj['features'][0]['properties'].items())[:8]}")
    else:
        print(f"  {r.status_code if r is not None else 'ERR'} {u}")
r = get("https://www.geoboundaries.org/api/current/gbOpen/PER/ADM3/")
print("  geoboundaries:", r.status_code if r is not None else "ERR", (r.text[:300] if r is not None else ""))

print("== inei-microdatos (ENAPRES catalogue check)")
for cmd in [["inei-microdatos", "--help"], ["inei-microdatos", "list", "--survey", "enapres"]]:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        print("$", " ".join(cmd)); print(out.stdout[-3000:]); print(out.stderr[-1500:])
    except Exception as e:
        print("FAIL", cmd, e)
