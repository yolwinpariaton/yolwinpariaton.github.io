"""Run the SQL files in analysis/sql against the DuckDB database and save the results."""
import duckdb

from common import DATA, DB_PATH, ROOT, write_json

OUT = DATA / "sql"


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    for path in sorted((ROOT / "analysis" / "sql").glob("*.sql")):
        df = con.execute(path.read_text()).df()
        print(path.name, len(df), "rows")
        print(df.head(12).to_string())
        write_json({"query": path.read_text(), "rows": df.to_dict(orient="records")},
                   OUT / f"{path.stem}.json")


if __name__ == "__main__":
    main()
