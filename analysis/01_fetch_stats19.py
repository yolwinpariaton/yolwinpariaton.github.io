"""Download DfT road safety open data (STATS19) and load it into DuckDB.

Source: Department for Transport, Road Safety Data
https://www.gov.uk/government/statistical-data-sets/road-safety-open-data
"""
import duckdb
import pandas as pd

from common import DB_PATH, RAW, STATS19_BASE, clean_name, download

FILES = {
    "collisions": "dft-road-casualty-statistics-collision-1979-latest-published-year.csv",
    "casualties_5y": "dft-road-casualty-statistics-casualty-last-5-years.csv",
    "vehicles_5y": "dft-road-casualty-statistics-vehicle-last-5-years.csv",
}
GUIDE_URL = (
    "https://assets.publishing.service.gov.uk/media/6ab2a71d997a4b2950cced58/"
    "dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx"
)
FIRST_YEAR = 2015


def load_table(con, table: str, csv_path, year_filter: bool) -> None:
    src = f"read_csv('{csv_path}', all_varchar=true, header=true, sample_size=-1)"
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()]
    select = ", ".join(f'"{c}" AS {clean_name(c)}' for c in cols)
    where = ""
    if year_filter:
        year_col = next(c for c in cols if clean_name(c) == "collision_year")
        where = f'WHERE TRY_CAST("{year_col}" AS INTEGER) >= {FIRST_YEAR}'
    con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT {select} FROM {src} {where}")
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {n:,} rows, columns: {[clean_name(c) for c in cols]}")


def main():
    con = duckdb.connect(str(DB_PATH))
    for table, name in FILES.items():
        path = download(STATS19_BASE + name, RAW / name)
        load_table(con, table, path, year_filter=(table == "collisions"))
        path.unlink()  # free runner disk space

    print(con.execute(
        "SELECT collision_year, COUNT(*) FROM collisions GROUP BY 1 ORDER BY 1"
    ).fetchall())

    # Variable lookup: codes to labels
    guide = download(GUIDE_URL, RAW / "guide.xlsx")
    sheets = pd.read_excel(guide, sheet_name=None)
    frames = []
    for name, df in sheets.items():
        df.columns = [str(c).strip().lower() for c in df.columns]
        field = next((c for c in df.columns if "field" in c), None)
        code = next((c for c in df.columns if "code" in c), None)
        label = next((c for c in df.columns if "label" in c), None)
        table = next((c for c in df.columns if "table" in c), None)
        if not (field and code and label):
            print(f"guide sheet {name!r} skipped, columns {list(df.columns)}")
            continue
        out = pd.DataFrame({
            "table": df[table] if table else name,
            "field": df[field].ffill().astype(str).map(clean_name),
            "code": df[code].astype(str).str.replace(r"\.0$", "", regex=True).str.strip(),
            "label": df[label].astype(str).str.strip(),
        })
        frames.append(out)
    guide_df = pd.concat(frames).dropna()
    guide_df.to_csv(RAW / "guide.csv", index=False)
    print(f"guide: {len(guide_df)} code labels, fields: {sorted(guide_df.field.unique())[:80]}")


if __name__ == "__main__":
    main()
