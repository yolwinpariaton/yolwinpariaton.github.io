/* Charts and maps for the "Lethal violence in Peru" page. Same look as charts.js. */
(function () {
  const TEAL = "#0b6e69", GREY = "#9aa0a6", WARM = "#b8641a", INK = "#1b1d1f", RED = "#9e2a2b", LIGHT = "#e7e3da";
  const FONT = "Inter, system-ui, sans-serif";
  const config = {
    font: FONT, background: null, view: { stroke: null },
    axis: { labelColor: "#5d6166", titleColor: "#5d6166", labelFontSize: 12, titleFontSize: 12, titleFontWeight: 500,
            gridColor: "#ebe8e1", domainColor: "#c9c5bc", tickColor: "#c9c5bc" },
    legend: { labelFontSize: 12, titleFontSize: 12, labelColor: "#3a3e42", titleColor: "#5d6166" },
    range: { category: [TEAL, WARM, "#4a6fa5", "#8c5a9e", "#6b8e23", "#a0522d", GREY] }
  };
  const D = (f) => "/peru/data/" + f;
  const W = "container";
  const HEAT = ["#fbf1e6", "#f3c99a", "#e08a4a", "#b8641a", "#7a3a0c"];

  const specs = {
    /* 1. National homicide rate */
    "pe-national": {
      data: { url: D("homicides.json"), format: { property: "national" } },
      width: W, height: 330,
      encoding: { x: { field: "year", type: "quantitative", title: null, scale: { domain: [2010.6, 2025.4], zero: false, nice: false },
                       axis: { format: "d", values: [2011, 2013, 2015, 2017, 2019, 2021, 2023, 2025], labelAngle: 0 } } },
      layer: [
        { data: { values: [{ year: 2019.6, year2: 2020.4 }] }, mark: { type: "rect", color: "#f1ede4" },
          encoding: { x2: { field: "year2" } } },
        { data: { values: [{ year: 2020, t: "Lockdown" }] }, mark: { type: "text", fontSize: 11, color: "#5d6166", y: 12 },
          encoding: { text: { field: "t" } } },
        { data: { values: [{ year: 2018.5 }] }, mark: { type: "rule", color: "#c9c5bc", strokeDash: [3, 3] } },
        { data: { values: [{ year: 2018.4, t: "Revised method from 2019" }] }, mark: { type: "text", fontSize: 11, color: "#5d6166", align: "right", y: 316 },
          encoding: { text: { field: "t" } } },
        { transform: [{ filter: "datum.method != 'preliminary'" }],
          mark: { type: "line", color: RED, strokeWidth: 2.6, point: { filled: true, size: 45, color: RED } },
          encoding: { y: { field: "rate", type: "quantitative", title: "Homicides per 100,000 people", scale: { domain: [0, 12] } },
                      tooltip: [{ field: "year", title: "Year" }, { field: "deaths", title: "Victims", format: "," }, { field: "rate", title: "Rate per 100,000" }] } },
        { transform: [{ filter: "datum.year >= 2024" }],
          mark: { type: "line", color: RED, strokeWidth: 2.2, strokeDash: [4, 3] },
          encoding: { y: { field: "rate", type: "quantitative" } } },
        { transform: [{ filter: "datum.method == 'preliminary'" }],
          mark: { type: "point", filled: false, size: 70, color: RED, strokeWidth: 2 },
          encoding: { y: { field: "rate", type: "quantitative" }, tooltip: [{ field: "year" }, { field: "rate", title: "Preliminary rate" }] } },
        { transform: [{ filter: "datum.year == 2011 || datum.year == 2020 || datum.year == 2024" }],
          mark: { type: "text", dy: -13, fontSize: 12, fontWeight: 600, color: RED },
          encoding: { y: { field: "rate", type: "quantitative" }, text: { field: "rate" } } },
        { transform: [{ filter: "datum.year == 2025" }, { calculate: "datum.rate + ' prelim.'", as: "lab" }],
          mark: { type: "text", dy: -14, align: "right", fontSize: 12, fontWeight: 600, color: RED },
          encoding: { y: { field: "rate", type: "quantitative" }, text: { field: "lab" } } }
      ]
    },

    /* 2. Department map, 2024 rate */
    "pe-dept-map": {
      width: W, height: 560,
      data: { url: D("geo_departments.json"), format: { property: "features" } },
      transform: [{ lookup: "properties.code", from: { data: { url: D("homicides.json"), format: { property: "departments" } }, key: "code", fields: ["rate", "deaths"] } },
                  { calculate: "datum.rate ? datum.rate['2024'] : null", as: "r2024" },
                  { calculate: "datum.deaths ? datum.deaths['2024'] : null", as: "d2024" },
                  { calculate: "datum.rate ? datum.rate['2022'] : null", as: "r2022" }],
      projection: { type: "mercator" },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.8 },
      encoding: {
        color: { field: "r2024", type: "quantitative", title: "Per 100,000", scale: { type: "threshold", domain: [5, 8, 12, 16], range: HEAT },
                 legend: { orient: "bottom-left", direction: "vertical" } },
        tooltip: [{ field: "properties.name", title: "Department" }, { field: "r2024", title: "Rate 2024", format: ".1f" },
                  { field: "r2022", title: "Rate 2022", format: ".1f" }, { field: "d2024", title: "Victims 2024", format: "," }]
      }
    },

    /* 3. Change 2022 to 2024 by department (dumbbell) */
    "pe-dept-change": {
      data: { url: D("homicides.json"), format: { property: "departments" } },
      transform: [{ filter: "datum.name != 'Total' && datum.name != 'Lima'" },
                  { calculate: "datum.rate['2022']", as: "r2022" }, { calculate: "datum.rate['2024']", as: "r2024" },
                  { calculate: "datum.r2024 > datum.r2022 ? 'Rose' : 'Fell'", as: "dir" }],
      width: W, height: { step: 19 },
      encoding: { y: { field: "name", type: "nominal", sort: { field: "r2024", order: "descending" }, title: null } },
      layer: [
        { mark: { type: "rule", strokeWidth: 2 },
          encoding: { x: { field: "r2022", type: "quantitative", title: "Homicides per 100,000 people" }, x2: { field: "r2024" },
                      color: { field: "dir", type: "nominal", scale: { domain: ["Rose", "Fell"], range: [WARM, TEAL] }, title: "2022 to 2024" } } },
        { mark: { type: "point", filled: true, size: 45, color: GREY },
          encoding: { x: { field: "r2022", type: "quantitative" }, tooltip: [{ field: "name" }, { field: "r2022", title: "2022", format: ".1f" }] } },
        { mark: { type: "point", filled: true, size: 70 },
          encoding: { x: { field: "r2024", type: "quantitative" }, color: { field: "dir", type: "nominal" },
                      tooltip: [{ field: "name" }, { field: "r2022", title: "2022", format: ".1f" }, { field: "r2024", title: "2024", format: ".1f" }] } }
      ]
    },

    /* 4. Provinces with the highest rates */
    "pe-provinces": {
      data: { url: D("homicides.json"), format: { property: "provinces" } },
      transform: [{ window: [{ op: "rank", as: "rk" }], sort: [{ field: "r2024", order: "descending" }] }, { filter: "datum.rk <= 15" },
                  { calculate: "datum.name + ' (' + datum.dept + ')'", as: "label" }],
      width: W, height: { step: 22 },
      layer: [
        { mark: { type: "bar", color: WARM, cornerRadiusEnd: 2 },
          encoding: { y: { field: "label", type: "nominal", sort: "-x", title: null, axis: { labelLimit: 260 } },
                      x: { field: "r2024", type: "quantitative", title: "Homicides per 100,000 people, 2024" },
                      tooltip: [{ field: "label", title: "Province" }, { field: "r2022", title: "2022" }, { field: "r2023", title: "2023" }, { field: "r2024", title: "2024" }] } },
        { mark: { type: "rule", color: INK, strokeDash: [4, 3] }, encoding: { x: { datum: 10.1 } } },
        { mark: { type: "text", align: "left", dx: 4, y: -6, fontSize: 11, color: INK, text: "Peru 10.1" }, encoding: { x: { datum: 10.1 } } }
      ]
    },

    /* 5. National bubble map of districts */
    "pe-district-bubbles": {
      width: W, height: 620,
      projection: { type: "mercator" },
      layer: [
        { data: { url: D("geo_departments.json"), format: { property: "features" } },
          mark: { type: "geoshape", fill: "#f1eee7", stroke: "#cfcac0", strokeWidth: 0.7 } },
        { data: { url: D("homicides_districts.json") },
          transform: [{ filter: "datum.d2024 > 0 && isValid(datum.lon)" }],
          mark: { type: "circle", color: RED, opacity: 0.55, stroke: "#fff", strokeWidth: 0.4 },
          encoding: {
            longitude: { field: "lon", type: "quantitative" }, latitude: { field: "lat", type: "quantitative" },
            size: { field: "d2024", type: "quantitative", title: "Victims, 2024", scale: { range: [6, 900] }, legend: { orient: "bottom-left", values: [1, 10, 50, 150] } },
            tooltip: [{ field: "name", title: "District" }, { field: "prov", title: "Province" }, { field: "dept", title: "Department" },
                      { field: "d2022", title: "2022" }, { field: "d2023", title: "2023" }, { field: "d2024", title: "2024" }] } }
      ]
    },

    /* 6. Concentration curve */
    "pe-concentration": {
      data: { url: D("homicides.json"), format: { property: "concentration" } },
      width: W, height: 280,
      layer: [
        { mark: { type: "area", color: RED, opacity: 0.12, line: { color: RED, strokeWidth: 2 } },
          encoding: { x: { field: "n", type: "quantitative", title: "Districts, ranked from most to fewest homicides (2024)" },
                      y: { field: "share", type: "quantitative", title: "Cumulative share of victims (%)", scale: { domain: [0, 100] } },
                      tooltip: [{ field: "n", title: "Top districts" }, { field: "share", title: "Share of victims (%)" }] } },
        { data: { values: [{ n: 36, share: 50 }] }, mark: { type: "point", filled: true, size: 80, color: INK },
          encoding: { x: { field: "n", type: "quantitative" }, y: { field: "share", type: "quantitative" } } },
        { data: { values: [{ n: 36, share: 50, t: "36 districts: half of all victims" }] },
          mark: { type: "text", align: "left", dx: 10, dy: 10, fontSize: 12, fontWeight: 600, color: INK },
          encoding: { x: { field: "n", type: "quantitative" }, y: { field: "share", type: "quantitative" }, text: { field: "t" } } }
      ]
    },

    /* 7. Lima and Callao districts, homicides 2024 */
    "pe-lima-homicides": {
      width: W, height: 560,
      data: { url: D("geo_lima_callao.json"), format: { property: "features" } },
      transform: [{ lookup: "properties.ubigeo", from: { data: { url: D("homicides_districts.json") }, key: "ubigeo", fields: ["d2022", "d2023", "d2024"] } },
                  { calculate: "isValid(datum.d2024) ? datum.d2024 : 0", as: "v" }],
      projection: { type: "mercator" },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.7 },
      encoding: {
        color: { field: "v", type: "quantitative", title: "Victims, 2024", scale: { type: "threshold", domain: [5, 20, 50, 100], range: HEAT }, legend: { orient: "bottom-left" } },
        tooltip: [{ field: "properties.name", title: "District" }, { field: "d2022", title: "2022" }, { field: "d2023", title: "2023" }, { field: "v", title: "2024" }]
      }
    },

    /* 8. How people are killed: weapon and type, 2022 to 2024 */
    "pe-profile": {
      data: { url: D("homicides.json"), format: { property: "profile" } },
      transform: [{ fold: ["weapon", "type", "place"], as: ["k", "rows"] }, { flatten: ["rows"] },
                  { calculate: "datum.rows.category", as: "category" }, { calculate: "datum.rows.year", as: "year" }, { calculate: "datum.rows.pct", as: "pct" },
                  { filter: "(datum.k == 'weapon' && datum.category == 'Arma de fuego') || (datum.k == 'type' && datum.category == 'Sicariato') || (datum.k == 'place' && datum.category == 'Vía pública')" },
                  { calculate: "{'weapon':'Killed with a firearm','type':'Classified as contract killing (sicariato)','place':'Killed in the street'}[datum.k]", as: "label" }],
      facet: { field: "label", type: "nominal", title: null, sort: ["Killed with a firearm", "Killed in the street", "Classified as contract killing (sicariato)"],
               header: { labelFontSize: 13, labelFontWeight: 600, labelColor: INK, labelLimit: 260 } },
      columns: 3,
      spec: {
        width: 200, height: 200,
        layer: [
          { mark: { type: "bar", color: RED, width: 34, cornerRadiusEnd: 2 },
            encoding: { x: { field: "year", type: "ordinal", title: null, axis: { labelAngle: 0 } },
                        y: { field: "pct", type: "quantitative", title: "% of victims", scale: { domain: [0, 70] } },
                        tooltip: [{ field: "label" }, { field: "year" }, { field: "pct", title: "%" }] } },
          { mark: { type: "text", dy: -8, fontSize: 12, fontWeight: 600, color: INK },
            encoding: { x: { field: "year", type: "ordinal" }, y: { field: "pct", type: "quantitative" }, text: { field: "pct", format: ".1f" } } }
        ]
      }
    },

    /* 9. Victims by age, 2024 */
    "pe-age": {
      data: { url: D("homicides.json"), format: { property: "profile" } },
      transform: [{ calculate: "datum.age", as: "rows" }, { flatten: ["rows"] },
                  { calculate: "datum.rows.category", as: "category" }, { calculate: "datum.rows.year", as: "year" }, { calculate: "datum.rows.pct", as: "pct" },
                  { filter: "datum.year == '2024' && datum.category != 'No precisa'" },
                  { calculate: "replace(datum.category, ' años', '')", as: "age" }],
      width: W, height: 220,
      layer: [
        { mark: { type: "bar", color: TEAL, cornerRadiusEnd: 2 },
          encoding: { x: { field: "age", type: "ordinal", title: "Age of victim", sort: null, axis: { labelAngle: 0 } },
                      y: { field: "pct", type: "quantitative", title: "% of victims, 2024" }, tooltip: [{ field: "age" }, { field: "pct", title: "%" }] } },
        { mark: { type: "text", dy: -8, fontSize: 12, color: INK }, encoding: { x: { field: "age", type: "ordinal", sort: null }, y: { field: "pct", type: "quantitative" }, text: { field: "pct" } } }
      ]
    },

    /* 10. Crime did not rise, lethal crime did: index 2015 = 100 */
    "pe-two-trends": {
      data: { values: [] },
      width: W, height: 320,
      layer: [
        { mark: { type: "rule", color: "#c9c5bc" }, encoding: { y: { datum: 100 } } },
        { mark: { type: "line", strokeWidth: 2.4, point: { filled: true, size: 30 } },
          encoding: {
            x: { field: "year", type: "quantitative", title: null, axis: { format: "d", tickCount: 11 } },
            y: { field: "index", type: "quantitative", title: "Index, 2015 = 100", scale: { zero: false } },
            color: { field: "series", type: "nominal", title: null, legend: { orient: "top", labelLimit: 420 },
                     scale: { domain: ["Homicide rate", "People who were victims of any crime (survey)"], range: [RED, TEAL] } },
            tooltip: [{ field: "series" }, { field: "year" }, { field: "value", title: "Value" }, { field: "index", title: "Index", format: ".0f" }] } }
      ]
    },

    /* 11. Victimisation by department, 2025 */
    "pe-vict-map": {
      width: W, height: 560,
      data: { url: D("geo_departments.json"), format: { property: "features" } },
      transform: [{ calculate: "datum.properties.code == '15' ? '15M' : datum.properties.code", as: "vcode" },
                  { lookup: "vcode", from: { data: { url: D("victimisation.json"), format: { property: "departments" } }, key: "code", fields: ["v2025", "v2015", "name"] } }],
      projection: { type: "mercator" },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.8 },
      encoding: {
        color: { field: "v2025", type: "quantitative", title: "% victims", scale: { type: "threshold", domain: [18, 22, 26, 30], range: ["#e3f0ee", "#a8d1cb", "#5fa59c", "#1f7a72", "#0a4743"] },
                 legend: { orient: "bottom-left" } },
        tooltip: [{ field: "properties.name", title: "Department" }, { field: "v2025", title: "Victims 2025 (%)" }, { field: "v2015", title: "Victims 2015 (%)" }]
      }
    },

    /* 12. Why victims do not report */
    "pe-reasons": {
      data: { url: D("victimisation.json"), format: { property: "reasons" } },
      transform: [],
      width: W, height: 320,
      mark: { type: "line", strokeWidth: 2.2, point: { size: 20, filled: true } },
      encoding: {
        x: { field: "year", type: "quantitative", title: null, axis: { format: "d", tickCount: 11 } },
        y: { field: "pct", type: "quantitative", title: "% of victims who did not report" },
        color: { field: "reason", type: "nominal", title: null, legend: { orient: "right", labelLimit: 220 },
                 scale: { domain: ["It is a waste of time", "Did not know the offender", "Crime not important", "Distrust the police", "Fear of reprisals"],
                          range: [RED, GREY, "#c4b9a6", "#4a6fa5", "#8c5a9e"] } },
        strokeWidth: { condition: { test: "datum.reason == 'It is a waste of time'", value: 3.2 }, value: 1.6 },
        tooltip: [{ field: "reason" }, { field: "year" }, { field: "pct", title: "%" }]
      }
    },

    /* 13. Extortion complaints to prosecutors, by semester */
    "pe-extortion-trend": {
      data: { url: D("extortion.json"), format: { property: "semesters" } },
      width: W, height: 280,
      layer: [
        { mark: { type: "bar", color: WARM, cornerRadiusEnd: 2 },
          encoding: { x: { field: "semester", type: "ordinal", title: null, sort: null, axis: { labelAngle: 0 } },
                      y: { field: "complaints", type: "quantitative", title: "Extortion complaints" },
                      tooltip: [{ field: "semester" }, { field: "complaints", format: "," }] } },
        { mark: { type: "text", dy: -8, fontSize: 11, color: INK },
          encoding: { x: { field: "semester", type: "ordinal", sort: null }, y: { field: "complaints", type: "quantitative" }, text: { field: "complaints", format: "," } } }
      ]
    },

    /* 14. Extortion rate by department, first half of 2025 */
    "pe-extortion-map": {
      width: W, height: 560,
      data: { url: D("geo_departments.json"), format: { property: "features" } },
      transform: [{ lookup: "properties.code", from: { data: { url: D("extortion.json"), format: { property: "departments" } }, key: "code", fields: ["rate_2024h1", "rate_2025h1"] } }],
      projection: { type: "mercator" },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.8 },
      encoding: {
        color: { field: "rate_2025h1", type: "quantitative", title: "Per 10,000", scale: { type: "threshold", domain: [1, 2, 4, 6], range: HEAT }, legend: { orient: "bottom-left" } },
        tooltip: [{ field: "properties.name", title: "Department" }, { field: "rate_2025h1", title: "Jan to Jun 2025" }, { field: "rate_2024h1", title: "Jan to Jun 2024" }]
      }
    },

    /* 15. Extortion in Lima and Callao districts */
    "pe-lima-extortion": {
      width: W, height: 560,
      data: { url: D("geo_lima_callao.json"), format: { property: "features" } },
      transform: [{ lookup: "properties.key", from: { data: { url: D("extortion.json"), format: { property: "lima_districts" } }, key: "key", fields: ["rate_2024h1", "rate_2025h1"] } }],
      projection: { type: "mercator" },
      mark: { type: "geoshape", stroke: "#fff", strokeWidth: 0.7 },
      encoding: {
        color: { condition: { test: "!isValid(datum.rate_2025h1)", value: "#e7e3da" },
                 field: "rate_2025h1", type: "quantitative", title: "Per 10,000", scale: { type: "threshold", domain: [3, 5, 7, 10], range: HEAT }, legend: { orient: "bottom-left" } },
        tooltip: [{ field: "properties.name", title: "District" }, { field: "rate_2025h1", title: "Jan to Jun 2025" }, { field: "rate_2024h1", title: "Jan to Jun 2024" }]
      }
    }
  };

  // Reasons chart: reshape the year-keyed rows and translate labels
  const REASONS = { "Es una pérdida de tiempo": "It is a waste of time", "Desconoce al delincuente": "Did not know the offender",
                    "Delito de poca importancia": "Crime not important", "Desconfía de la Policía Nacional del Perú": "Distrust the police",
                    "Por miedo a represalias del agresor": "Fear of reprisals" };

  async function prepare(id, spec) {
    if (id === "pe-reasons") {
      const v = await (await fetch(D("victimisation.json"))).json();
      const rows = [];
      for (const [k, vals] of Object.entries(v.reasons)) if (REASONS[k]) for (const [y, p] of Object.entries(vals)) rows.push({ reason: REASONS[k], year: +y, pct: p });
      spec.data = { values: rows };
    }
    if (id === "pe-two-trends") {
      const [h, v] = await Promise.all([fetch(D("homicides.json")).then((r) => r.json()), fetch(D("victimisation.json")).then((r) => r.json())]);
      const rows = [];
      const hBase = h.national.find((d) => d.year === 2015).rate;
      h.national.filter((d) => d.year >= 2015).forEach((d) => rows.push({ series: "Homicide rate", year: d.year, value: d.rate, index: 100 * d.rate / hBase }));
      const nat = v.scope["Nacional urbano"];
      Object.entries(nat).forEach(([y, p]) => rows.push({ series: "People who were victims of any crime (survey)", year: +y, value: p, index: 100 * p / nat["2015"] }));
      spec.layer[1].data = { values: rows };
      delete spec.data;
    }
    return spec;
  }

  async function render(el) {
    const id = el.dataset.chart;
    if (!specs[id]) return;
    let spec = JSON.parse(JSON.stringify(specs[id]));
    try {
      spec = await prepare(id, spec);
      const full = Object.assign({ $schema: "https://vega.github.io/schema/vega-lite/v5.json", config: config,
                                   autosize: { type: "fit-x", contains: "padding" } }, spec);
      if (spec.facet) {
        delete full.autosize;
        const w = el.clientWidth || 600;
        full.columns = w < 640 ? 1 : 3;
        full.spec.width = Math.max(160, Math.floor((w - 90) / full.columns) - 30);
      }
      await vegaEmbed(el, full, { actions: { export: true, source: false, compiled: false, editor: false }, renderer: "svg" });
    } catch (err) {
      el.innerHTML = '<p class="muted small">Chart could not load.</p>';
      console.error(id, err);
    }
  }

  window.addEventListener("DOMContentLoaded", () => document.querySelectorAll(".chart[data-chart]").forEach(render));
})();
