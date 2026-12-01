"""Urbanisation in Latin America: a country typology from World Bank data.

Data: World Bank World Development Indicators API (v2).
Method: latest value per country (2015 onwards), standardised, k-means clustering,
with k chosen by silhouette score. PCA gives a 2D view of the clusters.
"""
import numpy as np
import pandas as pd
import requests
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from common import DATA, HEADERS, records, write_json

OUT = DATA / "latam"
API = "https://api.worldbank.org/v2"

INDICATORS = {
    "SP.URB.TOTL.IN.ZS": "urban_pct",          # urban population, % of total
    "SP.URB.GROW": "urban_growth",             # urban population growth, annual %
    "NY.GDP.PCAP.PP.KD": "gdp_pc_ppp",         # GDP per capita, PPP, constant international $
    "EN.POP.SLUM.UR.ZS": "slum_pct",           # population in slums, % of urban population
    "SI.POV.GINI": "gini",                     # Gini index
    "SP.POP.TOTL": "population",
}
FEATURES = ["urban_pct", "urban_growth", "log_gdp_pc", "slum_pct", "gini"]

ISO_NUM = {  # for joining to the world-110m map used by Vega-Lite
    "ARG": 32, "BHS": 44, "BLZ": 84, "BOL": 68, "BRA": 76, "BRB": 52, "CHL": 152, "COL": 170,
    "CRI": 188, "CUB": 192, "DOM": 214, "ECU": 218, "SLV": 222, "GTM": 320, "GUY": 328,
    "HTI": 332, "HND": 340, "JAM": 388, "MEX": 484, "NIC": 558, "PAN": 591, "PRY": 600,
    "PER": 604, "SUR": 740, "TTO": 780, "URY": 858, "VEN": 862, "PRI": 630, "ATG": 28,
    "DMA": 212, "GRD": 308, "KNA": 659, "LCA": 662, "VCT": 670,
}


def get(url, **params):
    params = {"format": "json", "per_page": 20000, **params}
    r = requests.get(url, params=params, headers=HEADERS, timeout=120)
    r.raise_for_status()
    meta, rows = r.json()
    return rows or []


def level(z, words):
    return words[0] if z < -0.5 else words[2] if z > 0.5 else words[1]


def name_clusters(data):
    """Plain-language names from how each group compares with the regional average."""
    cols = {"urban_pct": ("Less urban", "Urban", "Highly urban"),
            "gdp_pc_ppp": ("lower income", "middle income", "higher income"),
            "slum_pct": ("little informal housing", "some informal housing", "widespread informal housing")}
    z = (data.groupby("cluster")[list(cols)].mean() - data[list(cols)].mean()) / data[list(cols)].std()
    names = {}
    for c, row in z.iterrows():
        parts = [level(row[k], w) for k, w in cols.items()]
        names[c] = f"{parts[0]}, {parts[1]}, {parts[2]}"
    seen = {}
    for c in sorted(names):  # make repeated names unique
        n = names[c]
        seen[n] = seen.get(n, 0) + 1
        if list(names.values()).count(n) > 1:
            names[c] = f"{n} ({'AB'[seen[n] - 1] if seen[n] <= 2 else seen[n]})"
    return names


def main():
    countries = get(f"{API}/country")
    lac = {c["id"]: c["name"] for c in countries
           if c["region"]["id"] == "LCN" and c["incomeLevel"]["value"] != "Aggregates"}
    print(f"{len(lac)} Latin American and Caribbean economies")

    frames = []
    for code, name in INDICATORS.items():
        rows = get(f"{API}/country/{';'.join(lac)}/indicator/{code}", date="1990:2025")
        df = pd.DataFrame([{"iso3": r["countryiso3code"], "year": int(r["date"]), "value": r["value"]}
                           for r in rows if r["value"] is not None])
        df["indicator"] = name
        frames.append(df)
        print(code, len(df), "values, latest year", df.year.max())
    long = pd.concat(frames)

    # Trend chart: urban share since 1990 for the largest economies plus the region
    focus = ["BRA", "MEX", "COL", "ARG", "PER", "CHL"]
    trend = long[(long.indicator == "urban_pct") & long.iso3.isin(focus)].copy()
    trend["country"] = trend.iso3.map(lac)
    region = get(f"{API}/country/LCN/indicator/SP.URB.TOTL.IN.ZS", date="1990:2025")
    trend_region = pd.DataFrame([{"iso3": "LCN", "country": "Latin America and Caribbean",
                                  "year": int(r["date"]), "value": r["value"]}
                                 for r in region if r["value"] is not None])
    trend = pd.concat([trend, trend_region])[["country", "year", "value"]].round(2)

    # Latest value since 2015 for each indicator
    recent = long[long.year >= 2015].sort_values("year")
    latest = recent.groupby(["iso3", "indicator"]).agg(value=("value", "last"), year=("year", "last")).reset_index()
    wide = latest.pivot(index="iso3", columns="indicator", values="value")
    years = latest.pivot(index="iso3", columns="indicator", values="year")
    # urban growth: average 2015 onwards is steadier than one year
    wide["urban_growth"] = recent[recent.indicator == "urban_growth"].groupby("iso3").value.mean()
    wide["log_gdp_pc"] = np.log(wide["gdp_pc_ppp"])

    # Countries with at least 1 million people: small island states and territories use
    # very different urban definitions and would dominate the clusters.
    wide = wide[(wide["population"] >= 1_000_000) & wide.index.isin(ISO_NUM)]
    # Keep countries with at most one missing feature; fill the gap with the median
    missing = wide[FEATURES].isna().sum(axis=1)
    data = wide[missing <= 1].copy()
    imputed = data[FEATURES].isna()
    data[FEATURES] = data[FEATURES].fillna(data[FEATURES].median())
    print(f"{len(data)} countries in the clustering, {int(imputed.values.sum())} imputed values")

    X = StandardScaler().fit_transform(data[FEATURES])
    scores = {}
    for k in range(2, 7):
        km = KMeans(n_clusters=k, n_init=50, random_state=0).fit(X)
        scores[k] = silhouette_score(X, km.labels_)
    # prefer three or more groups unless two is clearly better
    k_best = max(range(3, 7), key=scores.get)
    if scores[2] > scores[k_best] + 0.05:
        k_best = 2
    km = KMeans(n_clusters=k_best, n_init=50, random_state=0).fit(X)
    pca = PCA(n_components=2).fit(X)
    pcs = pca.transform(X)

    data["cluster"] = km.labels_
    data["pc1"], data["pc2"] = pcs[:, 0].round(3), pcs[:, 1].round(3)
    # order clusters by income so labels are stable between runs
    order = data.groupby("cluster").gdp_pc_ppp.mean().sort_values().index
    data["cluster"] = data.cluster.map({c: i + 1 for i, c in enumerate(order)})
    data["country"] = data.index.map(lac)
    data["iso_num"] = data.index.map(ISO_NUM)
    data["imputed"] = [", ".join(f for f in FEATURES if imputed.loc[i, f]) for i in data.index]
    data["data_years"] = [", ".join(f"{f}: {int(years.loc[i, f])}" for f in ["slum_pct", "gini"]
                                    if f in years and pd.notna(years.loc[i, f])) for i in data.index]

    data["cluster_name"] = data.cluster.map(name_clusters(data))
    profiles = data.groupby("cluster")[["urban_pct", "urban_growth", "gdp_pc_ppp", "slum_pct", "gini"]].mean().round(1)
    profiles["countries"] = data.groupby("cluster").country.apply(lambda s: ", ".join(sorted(s)))
    profiles["n"] = data.groupby("cluster").size()
    profiles["name"] = profiles.index.map(name_clusters(data))
    print(profiles.to_string())

    loadings = pd.DataFrame(pca.components_.T, index=FEATURES, columns=["pc1", "pc2"]).round(3)
    out_cols = ["country", "iso_num", "cluster", "cluster_name", "pc1", "pc2", "urban_pct", "urban_growth",
                "gdp_pc_ppp", "slum_pct", "gini", "imputed", "data_years"]
    write_json({
        "countries": records(data.reset_index()[["iso3"] + out_cols].round(2)),
        "profiles": records(profiles.reset_index()),
        "silhouette": {str(k): round(v, 3) for k, v in scores.items()},
        "k": k_best,
        "explained_variance": [round(v, 3) for v in pca.explained_variance_ratio_],
        "loadings": records(loadings.reset_index().rename(columns={"index": "feature"})),
        "trend": records(trend),
    }, OUT / "typology.json")


if __name__ == "__main__":
    main()
