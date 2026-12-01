"""Download raw files the project needs (INEI reports, ENAPRES microdata info) into peru/raw/.

GitHub's servers can reach inei.gob.pe and gob.pe, but not datosabiertos.gob.pe or MINSA.
"""
import re
import subprocess
from pathlib import Path

import requests

RAW = Path("peru/raw")
RAW.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (research pipeline; github.com/yolwinpariaton)"}

PDFS = {
    # INEI / CEIC official homicide counts
    "homicidios_2011_2018.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1731/libro.pdf",
    "homicidios_2019_2020.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1869/libro.pdf",
    # INEI crime reports (police and prosecutor records)
    "registros_jul_dic_2025.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/boletines/boletin-seguidad-registros-jul_dic_2025.pdf",
    "registros_i_sem_2025.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/boletines/seguridad-i-semestre-2025.pdf",
    "registros_iv_trim_2024.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/boletines/boletin_seguridad_ivt24.pdf",
    # Victimisation reports (ENAPRES)
    "victimizacion_2025.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib2076/libro.pdf",
    "victimizacion_2024_cap01.pdf": "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib2013/cap01.pdf",
    # MININTER monthly police complaints report
    "peru_distrital_simple.geojson": "https://raw.githubusercontent.com/juaneladio/peru-geojson/master/peru_distrital_simple.geojson",
    "peru_departamental_simple.geojson": "https://raw.githubusercontent.com/juaneladio/peru-geojson/master/peru_departamental_simple.geojson",
    "sidpol_ene_2026.pdf": "https://cdn.www.gob.pe/uploads/document/file/9435842/7729200-reporte-de-denuncias-registradas-en-el-sidpol-a-enero-del-2026.pdf",
}
GOBPE_PAGES = {
    "muertes_violentas_2022_2024": "https://www.gob.pe/institucion/inei/informes-publicaciones/8310167-peru-muertes-violentas-asociadas-a-hechos-delictivos-dolosos-2022-2024",
    "homicidios_2021": "https://www.gob.pe/institucion/inei/informes-publicaciones/4982026-homicides-in-peru-counting-one-by-one-2021",
}


def save(name, url):
    try:
        r = requests.get(url, headers=H, timeout=180)
        print(f"{r.status_code} {len(r.content)/1e6:.1f} MB {name} <- {url}")
        if r.ok and len(r.content) > 1000:
            (RAW / name).write_bytes(r.content)
    except Exception as e:
        print(f"FAIL {name}: {e}")


for name, url in PDFS.items():
    save(name, url)

for key, page in GOBPE_PAGES.items():
    try:
        html = requests.get(page, headers=H, timeout=60).text
        links = sorted(set(re.findall(r'https://cdn\.www\.gob\.pe/uploads/document/file/[^"\']+', html)))
        print(f"{key}: {len(links)} files")
        for i, link in enumerate(links):
            ext = link.split("?")[0].rsplit(".", 1)[-1][:5]
            print("  ", link)
            save(f"{key}_{i}.{ext}", link)
    except Exception as e:
        print(f"FAIL page {key}: {e}")

# ENAPRES: what is in the catalogue?
for cmd in [["inei-microdatos", "download", "--help"],
            ["inei-microdatos", "list", "--help"],
            ["inei-microdatos", "search", "victima", "--survey", "enapres"],
            ["inei-microdatos", "search", "denuncia", "--survey", "enapres"]]:
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    print("$", " ".join(cmd)); print(out.stdout[-6000:]); print(out.stderr[-1000:])
