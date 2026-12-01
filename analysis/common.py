"""Shared paths and helpers for the analysis pipeline."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"            # large downloads, not committed
DATA = ROOT / "data"          # small processed files used by the website
DB_PATH = RAW / "stats19.duckdb"

RAW.mkdir(exist_ok=True)
DATA.mkdir(exist_ok=True)

STATS19_BASE = "https://data.dft.gov.uk/road-accidents-safety-data/"
HEADERS = {"User-Agent": "yolwinpariaton.github.io data pipeline (github.com/yolwinpariaton)"}


def download(url: str, dest: Path, chunk: int = 1 << 20) -> Path:
    """Stream a file to disk so large CSVs never sit in memory."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=600, headers=HEADERS) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for block in r.iter_content(chunk_size=chunk):
                f.write(block)
    print(f"downloaded {url} -> {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def clean_name(name: str) -> str:
    """DfT renamed 'accident' to 'collision' in 2025. Use one naming scheme."""
    n = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    return n.replace("accident", "collision")


def _jsonable(x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    if hasattr(x, "item"):
        return _jsonable(x.item())
    return x


def write_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    def walk(o):
        if isinstance(o, dict):
            return {str(k): walk(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [walk(v) for v in o]
        return _jsonable(o)

    path.write_text(json.dumps(walk(obj), separators=(",", ":")))
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size / 1e3:.1f} kB)")


def records(df) -> list[dict]:
    return df.to_dict(orient="records")
