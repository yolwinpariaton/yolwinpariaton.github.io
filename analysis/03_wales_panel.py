"""Build a local authority by quarter panel of road casualties for Wales and England.

Treatment: Wales changed the default limit on restricted roads from 30mph to 20mph
on 17 September 2023. Roads with a limit of 30mph or less are the treated roads.
"""
import duckdb
import pandas as pd

from common import DATA, DB_PATH, records, write_json

OUT = DATA / "wales"
OUT.mkdir(parents=True, exist_ok=True)

SQL = """
WITH base AS (
    SELECT
        local_authority_ons_district                    AS la_code,
        strptime("date", '%d/%m/%Y')::DATE              AS d,
        TRY_CAST(speed_limit AS INTEGER)                AS speed_limit,
        TRY_CAST(number_of_casualties AS INTEGER)       AS casualties,
        TRY_CAST(collision_severity AS INTEGER)         AS severity
    FROM collisions
    WHERE TRY_CAST(collision_year AS INTEGER) BETWEEN 2016 AND 2025
      AND (local_authority_ons_district LIKE 'W06%' OR local_authority_ons_district LIKE 'E0%')
)
SELECT
    la_code,
    year(d)                                            AS year,
    quarter(d)                                         AS quarter,
    CASE WHEN speed_limit <= 30 THEN 'low' ELSE 'high' END AS band,
    COUNT(*)                                           AS collisions,
    SUM(casualties)                                    AS casualties,
    SUM(CASE WHEN severity IN (1, 2) THEN 1 ELSE 0 END) AS ksi_collisions
FROM base
WHERE speed_limit IS NOT NULL AND speed_limit > 0
GROUP BY ALL
"""


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(SQL).df()
    print(df.groupby("year")[["collisions", "casualties"]].sum())

    # Balanced panel: keep areas with collisions on low-speed roads in every year.
    # This drops English districts whose codes changed in local government reorganisation.
    years = range(2016, 2026)
    low = df[df.band == "low"]
    keep = low.groupby("la_code").year.nunique()
    keep = keep[keep == len(years)].index
    df = df[df.la_code.isin(keep)]

    grid = pd.MultiIndex.from_product(
        [keep, years, [1, 2, 3, 4], ["low", "high"]], names=["la_code", "year", "quarter", "band"]
    ).to_frame(index=False)
    panel = grid.merge(df, how="left").fillna(0)
    panel["country"] = panel.la_code.str[0].map({"W": "Wales", "E": "England"})
    panel["london"] = panel.la_code.str.startswith("E09").astype(int)
    panel["period"] = panel.year.astype(str) + " Q" + panel.quarter.astype(str)
    panel.to_csv(OUT / "panel.csv", index=False)
    print(panel.groupby("country").la_code.nunique())

    # Validation against Welsh Government headline: casualties, all roads, 2023 Q4 to 2024 Q3
    w = panel[panel.country == "Wales"]
    t = w.year * 10 + w.quarter
    post = w[(t >= 20234) & (t <= 20243)].casualties.sum()
    pre = w[(t >= 20224) & (t <= 20233)].casualties.sum()
    check = {"wales_casualties_2023q4_2024q3": post, "wales_casualties_2022q4_2023q3": pre,
             "pct_change": round(100 * (post / pre - 1), 1)}
    print("validation", check)

    # Trend chart: low-speed road casualties, index 2022 average = 100
    trend = (panel[(panel.band == "low") & (panel.london == 0)]
             .groupby(["country", "year", "quarter"]).casualties.sum().reset_index())
    base = trend[trend.year == 2022].groupby("country").casualties.mean()
    trend["index"] = (100 * trend.casualties / trend.country.map(base)).round(1)
    trend["date"] = pd.to_datetime(dict(year=trend.year, month=(trend.quarter - 1) * 3 + 2, day=15)).dt.strftime("%Y-%m-%d")
    trend["group"] = trend.country.map({"Wales": "Wales", "England": "England (excluding London)"})

    # Map: change by Welsh local authority, 2024-25 average vs 2022, roads 30mph or less
    wl = w[w.band == "low"]
    by = wl.groupby(["la_code", "year"]).casualties.sum().unstack()
    change = pd.DataFrame({
        "code": by.index,
        "cas_2022": by[2022].values,
        "cas_2024_25_avg": ((by[2024] + by[2025]) / 2).values,
    })
    change["pct_change"] = (100 * (change.cas_2024_25_avg / change.cas_2022 - 1)).round(1)

    totals = (panel[panel.country == "Wales"].groupby(["year", "band"]).casualties.sum()
              .unstack().reset_index())
    write_json({
        "trend": records(trend[["date", "group", "casualties", "index"]]),
        "la_change": records(change),
        "wales_annual": records(totals),
        "validation": check,
        "n_areas": panel.groupby("country").la_code.nunique().to_dict(),
    }, OUT / "descriptives.json")


if __name__ == "__main__":
    main()
