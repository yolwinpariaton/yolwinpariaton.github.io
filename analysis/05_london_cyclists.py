"""Which London cyclist casualties end in death or serious injury?

Data: DfT STATS19, last five published years. Each row is a cyclist casualty in a
London borough. Target: killed or seriously injured (KSI).
Model: LightGBM, trained on earlier years and tested on the latest year,
explained with SHAP values.
"""
import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from common import DATA, DB_PATH, RAW, records, write_json

OUT = DATA / "london"
OUT.mkdir(parents=True, exist_ok=True)

SQL = """
SELECT
    c.collision_index,
    c.vehicle_reference,
    TRY_CAST(col.collision_year AS INTEGER)        AS year,
    strptime(col."date", '%d/%m/%Y')::DATE          AS d,
    TRY_CAST(split_part(col."time", ':', 1) AS INTEGER) AS hour,
    col.day_of_week, col.speed_limit, col.light_conditions, col.weather_conditions,
    col.road_surface_conditions, col.junction_detail, col.road_type, col.first_road_class,
    TRY_CAST(col.number_of_vehicles AS INTEGER)    AS number_of_vehicles,
    TRY_CAST(col.longitude AS DOUBLE)              AS lon,
    TRY_CAST(col.latitude AS DOUBLE)               AS lat,
    col.local_authority_ons_district               AS borough_code,
    c.age_band_of_casualty, c.sex_of_casualty,
    TRY_CAST(c.casualty_severity AS INTEGER)       AS severity,
    own.vehicle_manoeuvre                          AS cyclist_manoeuvre,
    own.first_point_of_impact                      AS cyclist_impact
FROM casualties_5y c
JOIN collisions col USING (collision_index)
LEFT JOIN vehicles_5y own ON own.collision_index = c.collision_index
                         AND own.vehicle_reference = c.vehicle_reference
WHERE c.casualty_type = '1'
  AND col.local_authority_ons_district LIKE 'E09%'
"""

VEH_SQL = """
SELECT v.collision_index, v.vehicle_reference, TRY_CAST(v.vehicle_type AS INTEGER) AS vtype
FROM vehicles_5y v
JOIN collisions col USING (collision_index)
WHERE col.local_authority_ons_district LIKE 'E09%'
"""

# Larger vehicles first: the "other party" is the largest vehicle the cyclist met.
PARTY_ORDER = [
    ("HGV or goods vehicle", {20, 21, 98}),
    ("Bus or coach", {10, 11}),
    ("Van", {19}),
    ("Car or taxi", {8, 9}),
    ("Motorcycle", {2, 3, 4, 5, 23, 97}),
    ("Another cyclist", {1}),
]


def other_party(types):
    if types is None or len(types) == 0:
        return "No other vehicle"
    s = {t for t in types if t is not None}
    for label, codes in PARTY_ORDER:
        if s & codes:
            return label
    return "Other vehicle"


def labeller():
    guide = pd.read_csv(RAW / "guide.csv", dtype=str)
    maps = {}
    for field, g in guide.groupby("field"):
        maps[field] = dict(zip(g.code, g.label))
    return maps


CAT = ["other_party", "speed_limit", "light_conditions", "weather_conditions",
       "road_surface_conditions", "junction_detail", "road_type", "first_road_class",
       "cyclist_manoeuvre", "cyclist_impact", "age_band_of_casualty", "sex_of_casualty",
       "day_of_week"]
NUM = ["hour", "month", "number_of_vehicles"]
NICE = {
    "other_party": "Other vehicle involved", "speed_limit": "Speed limit",
    "light_conditions": "Light conditions", "weather_conditions": "Weather",
    "road_surface_conditions": "Road surface", "junction_detail": "Junction type",
    "road_type": "Road type", "first_road_class": "Road class",
    "cyclist_manoeuvre": "Cyclist manoeuvre", "cyclist_impact": "Point of impact on bicycle",
    "age_band_of_casualty": "Cyclist age band", "sex_of_casualty": "Cyclist sex",
    "day_of_week": "Day of week", "hour": "Hour of day", "month": "Month",
    "number_of_vehicles": "Number of vehicles",
}


def wilson(k, n, z=1.96):
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return centre - half, centre + half


def main():
    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(SQL).df()
    print(f"{len(df):,} cyclist casualties in London; years {sorted(df.year.unique())}")
    veh = con.execute(VEH_SQL).df()
    by_collision = {k: list(zip(g.vehicle_reference, g.vtype)) for k, g in veh.groupby("collision_index")}
    df["other_types"] = [
        [t for ref, t in by_collision.get(ci, []) if ref != vr]
        for ci, vr in zip(df.collision_index, df.vehicle_reference)
    ]
    df = df[df.severity.isin([1, 2, 3])].copy()
    df["ksi"] = (df.severity <= 2).astype(int)
    df["month"] = pd.to_datetime(df.d).dt.month
    df["other_party"] = df.other_types.map(other_party)
    for c in ["hour", "month", "number_of_vehicles"]:
        df[c] = df[c].fillna(df[c].median())
    print(df.groupby("year").ksi.agg(["size", "mean"]))

    labels = labeller()
    source_field = {"cyclist_manoeuvre": "vehicle_manoeuvre", "cyclist_impact": "first_point_of_impact"}
    for c in CAT:
        if c == "other_party":
            continue
        m = labels.get(source_field.get(c, c), {})
        df[c] = df[c].astype(str).map(lambda v: m.get(v, v))
        df.loc[df[c].str.contains("missing|unknown|^-1$|^99$|Data missing", case=False, regex=True), c] = "Unknown"
        df[c] = df[c].astype("category")
    df["other_party"] = df.other_party.astype("category")

    years = sorted(df.year.unique())
    test_year = years[-1]
    train = df[df.year < test_year]
    test = df[df.year == test_year]
    X_cols = CAT + NUM

    # Early stopping on the last training year, then refit on all training years
    fit, val = train[train.year < test_year - 1], train[train.year == test_year - 1]
    params = dict(objective="binary", learning_rate=0.03, num_leaves=15, min_child_samples=80,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=2.0,
                  n_estimators=2000, verbose=-1, random_state=42,
                  deterministic=True, force_row_wise=True, n_jobs=1)
    probe = lgb.LGBMClassifier(**params)
    probe.fit(fit[X_cols], fit.ksi, eval_set=[(val[X_cols], val.ksi)], eval_metric="auc",
              callbacks=[lgb.early_stopping(100, verbose=False)])
    best = probe.best_iteration_ or 300
    params["n_estimators"] = best
    model = lgb.LGBMClassifier(**params).fit(train[X_cols], train.ksi)
    p_gbm = model.predict_proba(test[X_cols])[:, 1]

    # Baseline: logistic regression on the same features
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=30), CAT),
        ("num", "passthrough", NUM),
    ])
    logit = make_pipeline(pre, LogisticRegression(max_iter=3000, C=0.5))
    logit.fit(train[X_cols].astype({c: str for c in CAT}), train.ksi)
    p_log = logit.predict_proba(test[X_cols].astype({c: str for c in CAT}))[:, 1]

    base_rate = test.ksi.mean()
    metrics = {
        "train_years": f"{years[0]} to {test_year - 1}", "test_year": int(test_year),
        "n_train": len(train), "n_test": len(test), "best_iterations": int(best),
        "ksi_rate_test": round(base_rate, 3),
        "lightgbm": {"roc_auc": round(roc_auc_score(test.ksi, p_gbm), 3),
                     "avg_precision": round(average_precision_score(test.ksi, p_gbm), 3)},
        "logistic": {"roc_auc": round(roc_auc_score(test.ksi, p_log), 3),
                     "avg_precision": round(average_precision_score(test.ksi, p_log), 3)},
    }
    # Sensitivity: drop the fields that mostly record how well the collision was documented
    reporting = ["cyclist_manoeuvre", "cyclist_impact"]
    X_red = [c for c in X_cols if c not in reporting]
    red = lgb.LGBMClassifier(**params).fit(train[X_red], train.ksi)
    p_red = red.predict_proba(test[X_red])[:, 1]
    metrics["without_reporting_fields"] = {
        "roc_auc": round(roc_auc_score(test.ksi, p_red), 3),
        "avg_precision": round(average_precision_score(test.ksi, p_red), 3)}
    # Share of casualties where the cyclist's manoeuvre was not recorded, by severity
    unk = df.cyclist_manoeuvre.astype(str).eq("Unknown")
    metrics["manoeuvre_unknown_share"] = {
        "ksi": round(unk[df.ksi == 1].mean(), 3), "slight": round(unk[df.ksi == 0].mean(), 3)}

    # How concentrated is risk? KSI share among the 20% highest-scored casualties
    top = test.assign(p=p_gbm).sort_values("p", ascending=False)
    k = int(0.2 * len(top))
    metrics["top20_ksi_rate"] = round(top.head(k).ksi.mean(), 3)
    metrics["top20_share_of_ksi"] = round(top.head(k).ksi.sum() / top.ksi.sum(), 3)
    print(metrics)

    # SHAP on the test year
    explainer = shap.TreeExplainer(model)
    sv = explainer.shap_values(test[X_cols])
    if isinstance(sv, list):
        sv = sv[1]
    sv = np.asarray(sv)
    importance = pd.DataFrame({"feature": X_cols, "mean_abs_shap": np.abs(sv).mean(axis=0)})
    importance["label"] = importance.feature.map(NICE)
    importance = importance.sort_values("mean_abs_shap", ascending=False)
    importance["mean_abs_shap"] = importance.mean_abs_shap.round(4)

    # Effect of each category for the top categorical features
    effects = []
    for f in [f for f in importance.feature if f in CAT][:6]:
        j = X_cols.index(f)
        tmp = pd.DataFrame({"value": test[f].astype(str).values, "shap": sv[:, j]})
        g = tmp.groupby("value").shap.agg(["mean", "size"]).reset_index()
        g = g[(g["size"] >= 40) & (g.value != "Unknown")]
        for _, r in g.iterrows():
            effects.append({"feature": NICE[f], "value": r.value, "mean_shap": round(r["mean"], 3),
                            "n": int(r["size"])})

    # Raw KSI rates with 95% intervals (all years), for the descriptive chart
    rates = []
    for f in ["other_party", "speed_limit", "light_conditions"]:
        g = df.groupby(df[f].astype(str)).ksi.agg(["sum", "size"]).reset_index()
        g = g[(g["size"] >= 100) & (g[f] != "Unknown")]
        for _, r in g.iterrows():
            lo, hi = wilson(r["sum"], r["size"])
            rates.append({"feature": NICE[f], "value": r[f], "ksi_rate": round(r["sum"] / r["size"], 3),
                          "lo": round(lo, 3), "hi": round(hi, 3), "n": int(r["size"])})

    # Borough summary and KSI locations
    boroughs = df.groupby("borough_code").agg(casualties=("ksi", "size"), ksi=("ksi", "sum")).reset_index()
    boroughs["ksi_share"] = (boroughs.ksi / boroughs.casualties).round(3)
    boroughs["per_year"] = (boroughs.casualties / len(years)).round(0)
    points = df[(df.ksi == 1) & df.lon.notna()][["lon", "lat", "severity", "year"]].round(4)

    hours = df.groupby("hour").agg(casualties=("ksi", "size"), ksi=("ksi", "sum")).reset_index()

    write_json({
        "metrics": metrics, "importance": records(importance), "effects": effects,
        "rates": rates, "boroughs": records(boroughs), "hours": records(hours),
        "years": [int(y) for y in years], "n_casualties": len(df), "n_ksi": int(df.ksi.sum()),
    }, OUT / "model.json")
    write_json(records(points), OUT / "ksi_points.json")


if __name__ == "__main__":
    main()
