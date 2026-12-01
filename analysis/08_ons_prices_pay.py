"""UK prices and pay: monthly ONS time series.

Series (CDID / dataset):
  D7G7 / MM23  CPI annual rate, all items
  D7G8 / MM23  CPI annual rate, food and non-alcoholic beverages
  L55O / MM23  CPIH annual rate, all items
  KAI9 / LMS   Average weekly earnings, regular pay, annual growth (3-month average)
"""
import io
import re

import pandas as pd
import requests

from common import DATA, HEADERS, records, write_json

SERIES = {
    "CPI inflation": "/economy/inflationandpriceindices/timeseries/d7g7/mm23",
    "Food inflation": "/economy/inflationandpriceindices/timeseries/d7g8/mm23",
    "CPIH inflation": "/economy/inflationandpriceindices/timeseries/l55o/mm23",
    "Regular pay growth": "/employmentandlabourmarket/peopleinwork/earningsandworkinghours/timeseries/kai9/lms",
}
MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


def fetch(uri):
    urls = [f"https://www.ons.gov.uk/generator?format=csv&uri={uri}",
            f"https://www.ons.gov.uk{uri}/data"]
    for url in urls:
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            if url.endswith("/data"):
                months = r.json()["months"]
                return pd.DataFrame([(m["date"], float(m["value"])) for m in months if m["value"]],
                                    columns=["label", "value"])
            rows = list(pd.read_csv(io.StringIO(r.text), header=None).itertuples(index=False))
            out = [(str(a).strip(), float(b)) for a, b in rows
                   if re.fullmatch(r"\d{4} [A-Z]{3}", str(a).strip())]
            return pd.DataFrame(out, columns=["label", "value"])
        except Exception as e:
            print(f"{url} failed: {e}")
    raise SystemExit(f"could not fetch {uri}")


def main():
    frames = []
    for name, uri in SERIES.items():
        df = fetch(uri)
        df["date"] = [f"{l[:4]}-{MONTHS[l[5:8].upper()]:02d}-01" for l in df.label]
        df["series"] = name
        frames.append(df[df.date >= "2015-01-01"])
        print(name, len(df), "months, latest", df.date.max(), df.value.iloc[-1])
    data = pd.concat(frames)
    wide = data.pivot(index="date", columns="series", values="value")
    # Pay growth is a 3-month average, so deflate with the 3-month average of CPIH
    cpih_3m = wide["CPIH inflation"].rolling(3).mean()
    wide["Real regular pay growth"] = (wide["Regular pay growth"] - cpih_3m).round(1)
    peaks = {s: {"value": float(wide[s].max()), "date": wide[s].idxmax()} for s in SERIES}
    print("peaks", peaks)
    long = wide.reset_index().melt(id_vars="date", var_name="series", value_name="value").dropna()
    write_json({"series": records(long), "peaks": peaks, "latest": wide.index.max()},
               DATA / "ons" / "prices_pay.json")


if __name__ == "__main__":
    main()
