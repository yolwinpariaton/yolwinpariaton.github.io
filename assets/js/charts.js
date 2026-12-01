/* Chart definitions. Each <div class="chart" data-chart="id"> gets the matching spec. */
(function () {
  const TEAL = "#0b6e69", GREY = "#9aa0a6", WARM = "#b8641a", INK = "#1b1d1f", LIGHT = "#d7d3cb";
  const FONT = "Inter, system-ui, sans-serif";

  const config = {
    font: FONT,
    background: null,
    view: { stroke: null },
    axis: {
      labelColor: "#5d6166", titleColor: "#5d6166", labelFontSize: 12, titleFontSize: 12,
      titleFontWeight: 500, gridColor: "#ebe8e1", domainColor: "#c9c5bc", tickColor: "#c9c5bc"
    },
    legend: { labelFontSize: 12, titleFontSize: 12, labelColor: "#3a3e42", titleColor: "#5d6166", orient: "top" },
    title: { font: FONT, fontSize: 14, fontWeight: 600, anchor: "start", color: INK },
    range: { category: [TEAL, WARM, "#4a6fa5", "#8c5a9e", "#6b8e23", "#a0522d", GREY] }
  };

  const D = (p) => "/data/" + p;
  const W = "container";

  const specs = {
    /* ---------------- Wales 20mph ---------------- */
    "wales-trend": {
      data: { url: D("wales/descriptives.json"), format: { property: "trend" } },
      width: W, height: 320,
      layer: [
        { mark: { type: "rect", color: "#f1ede4" },
          data: { values: [{ a: "2020-01-01", b: "2021-12-31" }] },
          encoding: { x: { field: "a", type: "temporal" }, x2: { field: "b" } } },
        { mark: { type: "rule", color: INK, strokeDash: [4, 3] },
          data: { values: [{ d: "2023-09-17" }] }, encoding: { x: { field: "d", type: "temporal" } } },
        { mark: { type: "text", align: "right", dx: -6, dy: -130, fontSize: 11, color: INK },
          data: { values: [{ d: "2023-09-17", t: "20mph default, 17 Sep 2023" }] },
          encoding: { x: { field: "d", type: "temporal" }, text: { field: "t" } } },
        { mark: { type: "line", strokeWidth: 2.2, point: { size: 18 } },
          encoding: {
            x: { field: "date", type: "temporal", title: null, axis: { format: "%Y", tickCount: 10 } },
            y: { field: "index", type: "quantitative", title: "Index, 2022 average = 100", scale: { zero: false } },
            color: { field: "group", type: "nominal", title: null,
                     scale: { domain: ["Wales", "England (excluding London)"], range: [TEAL, GREY] } },
            tooltip: [{ field: "group", title: "Area" }, { field: "date", type: "temporal", format: "%Y Q%q", title: "Quarter" },
                      { field: "casualties", format: ",", title: "Casualties" }, { field: "index", title: "Index" }]
          } }
      ]
    },
    "wales-event": {
      data: { url: D("wales/did_results.json"), format: { property: "event_study" } },
      width: W, height: 320,
      layer: [
        { mark: { type: "rule", color: INK, strokeDash: [4, 3] },
          data: { values: [{ d: "2023-08-15" }] }, encoding: { x: { field: "d", type: "temporal" } } },
        { mark: { type: "rule", color: "#c9c5bc" }, encoding: { y: { datum: 0 } } },
        { mark: { type: "rule", strokeWidth: 1.4 },
          encoding: {
            x: { field: "date", type: "temporal", title: null, axis: { format: "%Y", tickCount: "year" } },
            y: { field: "ci_low", type: "quantitative" }, y2: { field: "ci_high" },
            color: { condition: { test: "datum.rel >= 0", value: TEAL }, value: GREY } } },
        { mark: { type: "point", filled: true, size: 45 },
          encoding: {
            x: { field: "date", type: "temporal" },
            y: { field: "pct", type: "quantitative", title: "Difference vs England, % (2023 Q2 = 0)" },
            color: { condition: { test: "datum.rel >= 0", value: TEAL }, value: GREY },
            tooltip: [{ field: "period", title: "Quarter" }, { field: "pct", title: "Estimate (%)" },
                      { field: "ci_low", title: "95% CI low" }, { field: "ci_high", title: "95% CI high" }] } }
      ]
    },
    "wales-robust": {
      data: { url: D("wales/did_results.json"), format: { property: "results" } },
      width: W, height: { step: 34 },
      encoding: { y: { field: "model", type: "nominal", sort: null, title: null, axis: { labelLimit: 380, labelFontSize: 12.5 } } },
      layer: [
        { mark: { type: "rule", color: "#c9c5bc" }, encoding: { x: { datum: 0 } } },
        { mark: { type: "rule", strokeWidth: 2 },
          encoding: { x: { field: "ci_low", type: "quantitative", title: "Estimated change in casualties (%), 95% CI" }, x2: { field: "ci_high" },
                      color: { condition: { test: "indexof(datum.model, 'Faster roads') >= 0 || indexof(datum.model, 'biased') >= 0 || indexof(datum.model, 'assumes') >= 0", value: GREY }, value: TEAL } } },
        { mark: { type: "point", filled: true, size: 70 },
          encoding: { x: { field: "pct_effect", type: "quantitative" },
                      color: { condition: { test: "indexof(datum.model, 'Faster roads') >= 0 || indexof(datum.model, 'biased') >= 0 || indexof(datum.model, 'assumes') >= 0", value: GREY }, value: TEAL },
                      tooltip: [{ field: "model" }, { field: "pct_effect", title: "Effect (%)" }, { field: "ci_low" }, { field: "ci_high" }, { field: "p_value", title: "p-value" }] } }
      ]
    },
    "wales-map": {
      width: W, height: 420,
      data: { url: D("geo/wales_las.geojson"), format: { property: "features" } },
      transform: [{ lookup: "properties.code", from: { data: { url: D("wales/descriptives.json"), format: { property: "la_change" } },
                    key: "code", fields: ["pct_change", "cas_2022", "cas_2024_25_avg"] } }],
      projection: { type: "mercator" },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.8 },
      encoding: {
        color: { field: "pct_change", type: "quantitative", title: "% change",
                 scale: { domainMid: 0, range: [TEAL, "#f4f1ea", WARM] }, legend: { orient: "left", gradientLength: 160 } },
        tooltip: [{ field: "properties.name", title: "Local authority" }, { field: "pct_change", title: "Change (%)" },
                  { field: "cas_2022", title: "Casualties 2022" }, { field: "cas_2024_25_avg", title: "Yearly average 2024-25" }]
      }
    },

    /* ---------------- London cyclists ---------------- */
    "ldn-importance": {
      data: { url: D("london/model.json"), format: { property: "importance" } },
      width: W, height: { step: 24 },
      mark: { type: "bar", color: TEAL, cornerRadiusEnd: 2 },
      encoding: {
        y: { field: "label", type: "nominal", sort: "-x", title: null, axis: { labelLimit: 260 } },
        x: { field: "mean_abs_shap", type: "quantitative", title: "Mean absolute SHAP value (log-odds)", axis: { tickCount: 5, format: ".1f" } },
        tooltip: [{ field: "label", title: "Feature" }, { field: "mean_abs_shap", title: "Mean |SHAP|" }]
      }
    },
    "ldn-effects": {
      data: { url: D("london/model.json"), format: { property: "effects" } },
      transform: [{ calculate: "datum.mean_shap > 0 ? 'Raises risk' : 'Lowers risk'", as: "dir" }],
      facet: { row: { field: "feature", type: "nominal", title: null, sort: null,
                      header: { labelOrient: "top", labelAngle: 0, labelAlign: "left", labelAnchor: "start", labelFontWeight: 600, labelFontSize: 13, labelPadding: 8 } } },
      spec: {
        width: 560, height: { step: 20 },
        layer: [
          { mark: { type: "rule", color: "#c9c5bc" }, encoding: { x: { datum: 0 } } },
          { mark: { type: "bar", cornerRadiusEnd: 2 },
            encoding: {
              y: { field: "value", type: "nominal", sort: "-x", title: null, axis: { labelLimit: 300 } },
              x: { field: "mean_shap", type: "quantitative", title: "Average SHAP value (log-odds of KSI)" },
              color: { field: "dir", type: "nominal", scale: { domain: ["Raises risk", "Lowers risk"], range: [WARM, TEAL] }, title: null },
              tooltip: [{ field: "value" }, { field: "mean_shap", title: "Avg SHAP" }, { field: "n", title: "Casualties", format: "," }] } }
        ]
      },
      resolve: { scale: { y: "independent" } }
    },
    "ldn-rates": {
      data: { url: D("london/model.json"), format: { property: "rates" } },
      transform: [{ filter: "datum.feature == 'Other vehicle involved'" }],
      width: W, height: { step: 30 },
      layer: [
        { mark: { type: "rule", strokeWidth: 2, color: GREY },
          encoding: { y: { field: "value", type: "nominal", sort: "-x", title: null }, x: { field: "lo", type: "quantitative", axis: { format: ".0%" }, title: "Share of cyclist casualties killed or seriously injured (95% CI)" }, x2: { field: "hi" } } },
        { mark: { type: "point", filled: true, size: 80, color: TEAL },
          encoding: { y: { field: "value", type: "nominal", sort: "-x" }, x: { field: "ksi_rate", type: "quantitative" },
                      tooltip: [{ field: "value", title: "Other party" }, { field: "ksi_rate", format: ".1%", title: "KSI share" }, { field: "n", format: ",", title: "Casualties" }] } }
      ]
    },
    "ldn-map": {
      width: W, height: 460,
      projection: { type: "mercator" },
      layer: [
        { data: { url: D("geo/london_boroughs.geojson"), format: { property: "features" } },
          transform: [{ lookup: "properties.code", from: { data: { url: D("london/model.json"), format: { property: "boroughs" } },
                        key: "borough_code", fields: ["casualties", "ksi", "ksi_share", "per_year"] } }],
          mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.8 },
          encoding: {
            color: { field: "ksi", type: "quantitative", title: "KSI cyclists", scale: { scheme: "teals" }, legend: { orient: "left", gradientLength: 140 } },
            tooltip: [{ field: "properties.name", title: "Borough" }, { field: "casualties", title: "Cyclist casualties", format: "," },
                      { field: "ksi", title: "Killed or seriously injured", format: "," }, { field: "ksi_share", title: "KSI share", format: ".1%" }] } },
        { data: { url: D("london/ksi_points.json") },
          transform: [{ filter: "datum.severity == 1" }],
          mark: { type: "circle", size: 22, color: WARM, opacity: 0.9, stroke: "#fff", strokeWidth: 0.5 },
          encoding: { longitude: { field: "lon", type: "quantitative" }, latitude: { field: "lat", type: "quantitative" },
                      tooltip: [{ field: "year", title: "Fatal collision, year" }] } }
      ]
    },
    "ldn-hours": {
      data: { url: D("london/model.json"), format: { property: "hours" } },
      transform: [{ calculate: "datum.ksi / datum.casualties", as: "share" }],
      width: W, height: 260,
      layer: [
        { mark: { type: "bar", color: LIGHT },
          encoding: { x: { field: "hour", type: "ordinal", title: "Hour of day", axis: { labelAngle: 0 } },
                      y: { field: "casualties", type: "quantitative", title: "Cyclist casualties" },
                      tooltip: [{ field: "hour" }, { field: "casualties", format: "," }, { field: "ksi", format: ",", title: "KSI" }, { field: "share", format: ".1%", title: "KSI share" }] } },
        { mark: { type: "bar", color: TEAL },
          encoding: { x: { field: "hour", type: "ordinal" }, y: { field: "ksi", type: "quantitative" } } }
      ]
    },

    /* ---------------- Latin America ---------------- */
    "latam-map": {
      width: W, height: 520,
      data: { url: "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/world-110m.json", format: { type: "topojson", feature: "countries" } },
      transform: [{ lookup: "id", from: { data: { url: D("latam/typology.json"), format: { property: "countries" } },
                    key: "iso_num", fields: ["country", "cluster_name", "urban_pct", "gdp_pc_ppp", "slum_pct", "gini"] } },
                  { filter: "isValid(datum.country)" }],
      projection: { type: "mercator", center: [-75, -12], scale: 300 },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.6 },
      encoding: {
        color: { field: "cluster_name", type: "nominal", title: null, legend: { orient: "bottom", columns: 1, labelLimit: 400 } },
        tooltip: [{ field: "country", title: "Country" }, { field: "cluster_name", title: "Group" },
                  { field: "urban_pct", title: "Urban population (%)" }, { field: "gdp_pc_ppp", title: "GDP per person (PPP $)", format: ",.0f" },
                  { field: "slum_pct", title: "Urban residents in slums (%)" }, { field: "gini", title: "Gini index" }]
      }
    },
    "latam-scatter": {
      data: { url: D("latam/typology.json"), format: { property: "countries" } },
      width: W, height: 380,
      layer: [
        { mark: { type: "point", filled: true, size: 90, opacity: 0.9 },
          encoding: {
            x: { field: "urban_pct", type: "quantitative", title: "Urban population, % of total", scale: { zero: false } },
            y: { field: "slum_pct", type: "quantitative", title: "Urban residents living in slums, %" },
            color: { field: "cluster_name", type: "nominal", title: null, legend: null },
            tooltip: [{ field: "country" }, { field: "cluster_name", title: "Group" }, { field: "urban_pct", title: "Urban %" },
                      { field: "slum_pct", title: "Slums %" }, { field: "gdp_pc_ppp", title: "GDP pc (PPP $)", format: ",.0f" }, { field: "imputed", title: "Imputed" }] } },
        { mark: { type: "text", dy: -9, fontSize: 10.5, color: "#3a3e42" },
          encoding: { x: { field: "urban_pct", type: "quantitative" }, y: { field: "slum_pct", type: "quantitative" }, text: { field: "iso3" } } }
      ]
    },
    "latam-trend": {
      data: { url: D("latam/typology.json"), format: { property: "trend" } },
      width: W, height: 320,
      mark: { type: "line", strokeWidth: 2 },
      encoding: {
        x: { field: "year", type: "quantitative", title: null, axis: { format: "d" } },
        y: { field: "value", type: "quantitative", title: "Urban population, % of total", scale: { zero: false } },
        color: { field: "country", type: "nominal", title: null },
        strokeDash: { condition: { test: "datum.country == 'Latin America and Caribbean'", value: [5, 3] }, value: [1, 0] },
        tooltip: [{ field: "country" }, { field: "year" }, { field: "value", title: "Urban %" }]
      }
    },

    /* ---------------- Portfolio ---------------- */
    "sql-heatmap": {
      data: { url: D("sql/cyclist_week_hour.json"), format: { property: "rows" } },
      transform: [{ calculate: "['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][datum.day_of_week - 1]", as: "day" }],
      width: W, height: 220,
      mark: { type: "rect", cornerRadius: 2 },
      encoding: {
        x: { field: "hour", type: "ordinal", title: "Hour of day", axis: { labelAngle: 0 } },
        y: { field: "day", type: "ordinal", sort: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], title: null },
        color: { field: "casualties", type: "quantitative", scale: { scheme: "teals" }, title: "Casualties" },
        tooltip: [{ field: "day" }, { field: "hour" }, { field: "casualties", format: "," }, { field: "ksi", format: ",", title: "KSI" }]
      }
    },
    "sql-roaduser": {
      data: { url: D("sql/ksi_by_road_user.json"), format: { property: "rows" } },
      transform: [{ filter: "datum.road_user != 'Other'" }],
      width: W, height: 280,
      mark: { type: "line", point: true, strokeWidth: 2 },
      encoding: {
        x: { field: "year", type: "ordinal", title: null, axis: { labelAngle: 0 } },
        y: { field: "ksi", type: "quantitative", title: "Killed or seriously injured" },
        color: { field: "road_user", type: "nominal", title: null },
        tooltip: [{ field: "road_user", title: "Road user" }, { field: "year" }, { field: "ksi", format: ",", title: "KSI" },
                  { field: "killed", format: ",", title: "Killed" }, { field: "ksi_change_pct", title: "Change on year (%)" }]
      }
    },
    "ons-prices-pay": {
      data: { url: D("ons/prices_pay.json"), format: { property: "series" } },
      transform: [{ filter: "indexof(['CPI inflation','Food inflation','Regular pay growth'], datum.series) >= 0" }],
      width: W, height: 340,
      layer: [
        { mark: { type: "rule", color: "#c9c5bc" }, encoding: { y: { datum: 2 } } },
        { mark: { type: "text", align: "left", x: 4, dy: -6, fontSize: 11, color: "#5d6166", text: "2% target" }, encoding: { y: { datum: 2 } } },
        { mark: { type: "line", strokeWidth: 2.2 },
          encoding: {
            x: { field: "date", type: "temporal", title: null, axis: { format: "%Y", tickCount: "year" } },
            y: { field: "value", type: "quantitative", title: "Annual change, %" },
            color: { field: "series", type: "nominal", title: null, scale: { domain: ["Food inflation", "CPI inflation", "Regular pay growth"], range: [WARM, INK, TEAL] } },
            tooltip: [{ field: "series" }, { field: "date", type: "temporal", format: "%b %Y" }, { field: "value", title: "%" }] } }
      ]
    },
    "ons-real-pay": {
      data: { url: D("ons/prices_pay.json"), format: { property: "series" } },
      transform: [{ filter: "datum.series == 'Real regular pay growth'" }, { calculate: "datum.value >= 0 ? 'Rising' : 'Falling'", as: "sign" }],
      width: W, height: 220,
      mark: { type: "bar" },
      encoding: {
        x: { field: "date", type: "temporal", title: null, axis: { format: "%Y", tickCount: "year" } },
        y: { field: "value", type: "quantitative", title: "Real pay growth, %" },
        color: { field: "sign", type: "nominal", scale: { domain: ["Rising", "Falling"], range: [TEAL, WARM] }, title: null },
        tooltip: [{ field: "date", type: "temporal", format: "%b %Y" }, { field: "value", title: "Real pay growth (%)" }]
      }
    },
    "ft-original": {
      data: { url: D("ft/uk_inflation_components.csv") },
      transform: [{ calculate: "toDate('1 ' + datum.Date)", as: "d" },
                  { fold: ["CPI", "Goods", "Services", "CPI excl energy food alcohol and tobacco"], as: ["series", "value"] }],
      width: W, height: 280,
      mark: { type: "line" },
      encoding: { x: { field: "d", type: "temporal", title: null }, y: { field: "value", type: "quantitative", title: null },
                  color: { field: "series", type: "nominal", title: null, legend: { orient: "right" } } }
    },
    "ft-redesign": {
      data: { url: D("ft/uk_inflation_components.csv") },
      transform: [{ calculate: "toDate('1 ' + datum.Date)", as: "d" },
                  { fold: ["Goods", "Services", "CPI"], as: ["series", "value"] },
                  { calculate: "toNumber(datum.value)", as: "value" },
                  { filter: "year(datum.d) >= 2019" }],
      width: W, height: 340,
      layer: [
        { mark: { type: "rect", color: "#f4f1ea" }, data: { values: [{ a: 2, b: 0 }] }, encoding: { y: { field: "a", type: "quantitative" }, y2: { field: "b" } } },
        { mark: { type: "rule", color: "#9aa0a6", strokeDash: [3, 3] }, encoding: { y: { datum: 2 } } },
        { mark: { type: "line", strokeWidth: 2.4 },
          encoding: {
            x: { field: "d", type: "temporal", title: null, axis: { format: "%Y", tickCount: "year" } },
            y: { field: "value", type: "quantitative", title: "Annual inflation, %" },
            color: { field: "series", type: "nominal", title: null, scale: { domain: ["Goods", "Services", "CPI"], range: [WARM, TEAL, INK] }, legend: null },
            strokeWidth: { condition: { test: "datum.series == 'CPI'", value: 1.4 }, value: 2.4 },
            tooltip: [{ field: "series" }, { field: "d", type: "temporal", format: "%b %Y" }, { field: "value", title: "%" }] } },
        { transform: [{ filter: "(datum.Date == 'Oct 2022' && datum.series != 'Services') || datum.Date == 'Nov 2025'" }],
          mark: { type: "text", align: "left", dx: 6, fontSize: 11.5, fontWeight: 600 },
          encoding: { x: { field: "d", type: "temporal" }, y: { field: "value", type: "quantitative" },
                      text: { field: "label" }, color: { field: "series", type: "nominal", legend: null } } }
      ]
    }
  };

  // Labels at line ends for the redesign
  specs["ft-redesign"].layer[3].transform.push({ calculate: "datum.series + ' ' + datum.value + '%'", as: "label" });

  function render(el) {
    const id = el.dataset.chart;
    const spec = specs[id];
    if (!spec) return;
    const full = Object.assign({ $schema: "https://vega.github.io/schema/vega-lite/v5.json", config: config, autosize: { type: "fit-x", contains: "padding" } }, spec);
    if (spec.facet) delete full.autosize;
    vegaEmbed(el, full, { actions: { export: true, source: false, compiled: false, editor: false }, renderer: "svg" })
      .catch((err) => { el.innerHTML = '<p class="muted small">Chart could not load.</p>'; console.error(id, err); });
  }

  window.addEventListener("DOMContentLoaded", () => document.querySelectorAll(".chart[data-chart]").forEach(render));
})();
