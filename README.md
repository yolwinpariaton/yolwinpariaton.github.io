# yolwinpariaton.github.io

Personal website of **Yolwin Pariaton**, economist and data scientist: <https://yolwinpariaton.github.io>

## What's here

| Page | What it shows | Main tools |
|---|---|---|
| [Wales 20mph evaluation](projects/wales-20mph.html) | Difference-in-differences estimate of the effect of Wales' 20mph default limit on road casualties | R (fixest), SQL, Python |
| [London cyclist severity](projects/london-cyclists.html) | Which circumstances make a cycling collision serious, with a temporally validated model and SHAP explanations | Python (LightGBM, scikit-learn, SHAP) |
| [Latin America urbanisation](projects/latin-america-urbanisation.html) | A typology of 20 countries from World Bank indicators | Python, World Bank API, k-means |
| [Portfolio](portfolio/) | SQL analysis, ONS prices and pay, a chart redesign, the data pipeline | DuckDB SQL, ONS API, Vega-Lite |
| [CV](cv.html) | Full CV, also as [PDF](cv/Yolwin_Pariaton_CV.pdf) | |

## How the data is built

Every chart reads small files in `data/`, produced by the scripts in `analysis/`. The [data pipeline workflow](.github/workflows/pipeline.yml) runs them on GitHub Actions every month and whenever the code changes:

1. `01_fetch_stats19.py` downloads DfT road safety data (STATS19) and loads it into DuckDB
2. `02_boundaries.py` gets local authority boundaries from the ONS Open Geography Portal
3. `03_wales_panel.py` builds a local authority by quarter panel
4. `04_wales_did.R` estimates the difference-in-differences and event study models
5. `05_london_cyclists.py` trains and explains the London cyclist model
6. `06_sql_queries.py` runs the queries in `analysis/sql/`
7. `07_latam_worldbank.py` calls the World Bank API and clusters countries
8. `08_ons_prices_pay.py` pulls ONS price and earnings series

Logs from the latest run are in `logs/`.

To run locally:

```bash
pip install -r analysis/requirements.txt
python analysis/01_fetch_stats19.py   # then the other scripts in order
Rscript analysis/04_wales_did.R      # needs fixest, data.table, jsonlite
python -m http.server                 # open http://localhost:8000
```

The CV PDF is generated from `tools/cv_source.txt` with `python tools/make_cv_pdf.py`.

## Data sources

All data is public: Department for Transport (STATS19), Office for National Statistics, World Bank World Development Indicators, ONS Open Geography Portal. Licensed under the Open Government Licence or the World Bank's CC BY 4.0 terms.
