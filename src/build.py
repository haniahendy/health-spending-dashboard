"""Fit spending against life expectancy and write a self-contained dashboard.

The model is deliberately simple and stated on the page: life expectancy is a
straight line in the log of health spending, fitted separately for each year.
The residual is what the page ranks countries by: years of life above or below
what countries spending the same amount get.

Run: python3 src/build.py
"""
import hashlib
import json
import pathlib
from datetime import date

import numpy as np
import pandas as pd
import plotly.offline as po

ROOT = pathlib.Path(__file__).resolve().parent.parent
PANEL = ROOT / "data" / "panel.csv"
OUT = ROOT / "dashboard" / "index.html"


def fit_year(part: pd.DataFrame) -> dict:
    x = np.log10(part["spend"].values)
    y = part["life"].values
    slope, intercept = np.polyfit(x, y, 1)
    pred = slope * x + intercept
    resid = y - pred
    ss_res = float((resid ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return {
        "slope": float(slope), "intercept": float(intercept),
        "r2": 1 - ss_res / ss_tot if ss_tot else 0.0,
        "resid": resid, "pred": pred,
    }


def main() -> None:
    panel = pd.read_csv(PANEL)
    panel["resid"] = np.nan

    years = []
    for year, part in panel.groupby("year"):
        f = fit_year(part)
        panel.loc[part.index, "resid"] = f["resid"]
        years.append({
            "y": int(year), "n": int(len(part)),
            "slope": round(f["slope"], 4), "icpt": round(f["intercept"], 4),
            "r2": round(f["r2"], 4),
            "ms": round(float(part["spend"].median()), 1),
            "ml": round(float(part["life"].median()), 2),
        })

    rows = [
        [r.iso3, r.name, r.region, r.income, int(r.year), round(float(r.spend), 1),
         round(float(r.life), 2), round(float(r.resid), 2)]
        for r in panel.itertuples()
    ]

    payload = {
        "meta": {
            "source": "World Bank World Development Indicators",
            "source_url": "https://data.worldbank.org",
            "indicators": {
                "spend": "SH.XPD.CHEX.PC.CD current health expenditure per capita, current US$",
                "life": "SP.DYN.LE00.IN life expectancy at birth, total years",
            },
            "licence": "CC BY 4.0",
            "snapshot": json.loads((ROOT / "data" / "snapshot.json").read_text()),
            "panel_sha256": hashlib.sha256(PANEL.read_bytes()).hexdigest()[:16],
            "rows": int(len(panel)),
            "countries": int(panel["iso3"].nunique()),
            "years": [int(panel["year"].min()), int(panel["year"].max())],
            "built": date.today().isoformat(),
            "regions": sorted(panel["region"].unique().tolist()),
            "incomes": ["Low income", "Lower middle income", "Upper middle income", "High income"],
        },
        "years": years,
        "rows": rows,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    html = TEMPLATE.replace("__PLOTLY__", po.get_plotlyjs()).replace("__DATA__", json.dumps(payload, separators=(",", ":")))
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB)")
    last = years[-1]
    print(f"{len(panel):,} country-years, {panel['iso3'].nunique()} countries, "
          f"{payload['meta']['years'][0]}-{payload['meta']['years'][1]}")
    print(f"{last['y']}: slope {last['slope']:.2f} years per decade of spend, R2 {last['r2']:.3f}")


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What does health spending buy?</title>
<style>
  :root { --ink:#eef2f6; --muted:#93a4b4; --line:#22303d; --accent:#57c4a3; --warm:#e8a33d; --bg:#0b1319; --card:#111d26; }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font-family:-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; line-height:1.5; }
  .wrap { max-width:1180px; margin:0 auto; padding:28px 18px 60px; }
  h1 { font-size:26px; margin:0 0 6px; letter-spacing:-0.01em; }
  .sub { color:var(--muted); font-size:14px; margin:0 0 6px; max-width:860px; }
  .src { color:var(--muted); font-size:12px; margin:8px 0 20px; }
  .kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:10px; margin-bottom:18px; }
  .kpi { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }
  .kpi .label { font-size:11px; letter-spacing:0.06em; text-transform:uppercase; color:var(--muted); }
  .kpi .value { font-size:23px; font-weight:700; margin-top:4px; font-variant-numeric:tabular-nums; }
  .kpi .note { font-size:11.5px; color:var(--muted); margin-top:2px; }
  .controls { display:flex; flex-wrap:wrap; gap:18px; align-items:flex-end; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-bottom:18px; }
  .ctl { display:flex; flex-direction:column; gap:6px; min-width:170px; }
  .ctl label { font-size:11px; letter-spacing:0.06em; text-transform:uppercase; color:var(--muted); }
  .ctl output { font-size:13px; font-weight:600; color:var(--accent); }
  input[type=range] { width:180px; accent-color:var(--accent); }
  select { background:#0d1720; color:var(--ink); border:1px solid var(--line); border-radius:8px; padding:7px 9px; font:inherit; font-size:13px; }
  .panel { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:6px 10px 10px; margin-bottom:16px; }
  .panel h2 { font-size:14px; margin:12px 8px 0; font-weight:600; }
  .panel p.cap { font-size:12.5px; color:var(--muted); margin:4px 8px 0; max-width:900px; }
  .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  @media (max-width:880px) { .grid2 { grid-template-columns:1fr; } }
  footer { color:var(--muted); font-size:12px; margin-top:24px; border-top:1px solid var(--line); padding-top:14px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>What does health spending buy?</h1>
  <p class="sub">Health spending per person against life expectancy at birth, 193 countries, 2000&ndash;2021.
     Spending is plotted on a log scale, because the difference between $50 and $500 a year matters more than
     between $5,000 and $5,450. The line is a fit through that year's countries; the countries above it buy
     more years than their spending predicts.</p>
  <p class="src">Data: World Bank World Development Indicators, CC BY 4.0, pulled <span id="meta-date"></span>,
     <span id="meta-rows"></span> country-years. Spending is current US$ per person, not adjusted for purchasing power.</p>

  <div class="kpis" id="kpis"></div>

  <div class="controls">
    <div class="ctl">
      <label for="ctl-year">Year</label>
      <input type="range" id="ctl-year" min="2000" max="2021" step="1" value="2021">
      <output id="out-year">2021</output>
    </div>
    <div class="ctl">
      <label for="ctl-region">Region</label>
      <select id="ctl-region"></select>
    </div>
    <div class="ctl">
      <label for="ctl-income">Income group</label>
      <select id="ctl-income"></select>
    </div>
    <div class="ctl">
      <label for="ctl-rank">Ranking</label>
      <select id="ctl-rank">
        <option value="top">Most years above their spending</option>
        <option value="bottom">Most years below their spending</option>
      </select>
    </div>
  </div>

  <div class="panel">
    <h2>Spending and life expectancy</h2>
    <p class="cap" id="cap-scatter"></p>
    <div id="fig-scatter" style="height:430px"></div>
  </div>

  <div class="grid2">
    <div class="panel">
      <h2>Who beats their spending level</h2>
      <p class="cap" id="cap-rank"></p>
      <div id="fig-rank" style="height:380px"></div>
    </div>
    <div class="panel">
      <h2>Years gained per doubling of spending</h2>
      <p class="cap" id="cap-gain">Fitted separately for every year.</p>
      <div id="fig-gain" style="height:380px"></div>
    </div>
  </div>

  <div class="grid2">
    <div class="panel">
      <h2>Median life expectancy over time</h2>
      <p class="cap">Median across the countries with data each year. The fall at the end is the COVID years.</p>
      <div id="fig-trend-life" style="height:320px"></div>
    </div>
    <div class="panel">
      <h2>Median spending over time</h2>
      <p class="cap">Median health spending per person, current US$, log scale: it rose about four-fold while
         median life expectancy rose about two years.</p>
      <div id="fig-trend-spend" style="height:320px"></div>
    </div>
  </div>

  <footer>
    Built by Hania Khaled. Data: World Bank WDI (CC BY 4.0). Code: MIT. The fit is descriptive, not causal:
    it says what countries at a given spending level achieve, not what more money would buy them.
  </footer>
</div>

<script>__PLOTLY__</script>
<script>
const DATA = __DATA__;
const BASE = {
  paper_bgcolor: "#111d26", plot_bgcolor: "#111d26",
  font: { color: "#eef2f6", size: 12 },
  margin: { l: 56, r: 18, t: 12, b: 44 },
  xaxis: { gridcolor: "#1c2a36", zerolinecolor: "#1c2a36" },
  yaxis: { gridcolor: "#1c2a36", zerolinecolor: "#1c2a36" },
  showlegend: false
};
const CFG = { displayModeBar: false, responsive: true };
const REGION_COLORS = {
  "East Asia & Pacific": "#57c4a3", "Europe & Central Asia": "#4ea8de",
  "Latin America & Caribbean": "#e8a33d", "Middle East, North Africa, Afghanistan & Pakistan": "#c084fc",
  "North America": "#f0745f", "South Asia": "#f0d97a", "Sub-Saharan Africa": "#8fd694"
};
const state = { year: 2021, region: "All regions", income: "All income groups", rank: "top" };

const rowsByYear = new Map();
for (const r of DATA.rows) {
  if (!rowsByYear.has(r[4])) rowsByYear.set(r[4], []);
  rowsByYear.get(r[4]).push(r);
}

function currentRows() {
  const all = rowsByYear.get(state.year) || [];
  return all.filter(r => (state.region === "All regions" || r[2] === state.region) &&
                         (state.income === "All income groups" || r[3] === state.income));
}
function yearStat(y) { return DATA.years.find(d => d.y === y); }
function money(v) {
  if (v >= 1000) return "$" + (v / 1000).toFixed(1) + "k";
  return "$" + Math.round(v);
}

function kpis() {
  const rows = currentRows();
  const st = yearStat(state.year);
  const lives = rows.map(r => r[6]).sort((a, b) => a - b);
  const spend = rows.map(r => r[5]).sort((a, b) => a - b);
  const median = arr => arr.length ? arr[Math.floor(arr.length / 2)] : NaN;
  const gainPerDoubling = st ? st.slope * Math.log10(2) : NaN;
  const cards = [
    ["Countries in view", rows.length.toLocaleString(), state.year + " with both numbers"],
    ["Median life expectancy", lives.length ? median(lives).toFixed(1) + " yrs" : "n/a", "half the countries are above"],
    ["Median spending", spend.length ? money(median(spend)) : "n/a", "per person per year"],
    ["Fit R²", st ? st.r2.toFixed(2) : "n/a", "share of the spread the fit explains"],
    ["Years per doubling", isFinite(gainPerDoubling) ? "+" + gainPerDoubling.toFixed(1) + " yrs" : "n/a", "associated, not caused"]
  ];
  document.getElementById("kpis").innerHTML = cards.map(c =>
    `<div class="kpi"><div class="label">${c[0]}</div><div class="value">${c[1]}</div><div class="note">${c[2]}</div></div>`
  ).join("");
}

function drawScatter() {
  const rows = currentRows();
  const st = yearStat(state.year);
  const traces = [];
  const groups = [...new Set(rows.map(r => r[2]))].sort();
  for (const g of groups) {
    const part = rows.filter(r => r[2] === g);
    traces.push({
      x: part.map(r => r[5]), y: part.map(r => r[6]), mode: "markers", type: "scatter",
      name: g, marker: { size: 6, color: REGION_COLORS[g] || "#93a4b4", opacity: 0.8 },
      text: part.map(r => `${r[1]}<br>${money(r[5])} per person, ${r[6].toFixed(1)} years<br>${r[7] >= 0 ? "+" : ""}${r[7].toFixed(1)} years vs its spending`),
      hovertemplate: "%{text}<extra></extra>"
    });
  }
  if (st && rows.length > 5) {
    const xs = rows.map(r => Math.log10(r[5]));
    const lo = Math.min(...xs), hi = Math.max(...xs);
    const lineX = [Math.pow(10, lo), Math.pow(10, hi)];
    const lineY = [st.slope * lo + st.icpt, st.slope * hi + st.icpt];
    traces.push({ x: lineX, y: lineY, mode: "lines", type: "scatter", name: "fit",
      line: { color: "#eef2f6", width: 2, dash: "dot" }, hoverinfo: "skip" });
  }
  document.getElementById("cap-scatter").textContent = st
    ? `${state.year}: ${rows.length} countries in view. Each doubling of spending goes with about ${(st.slope * Math.log10(2)).toFixed(1)} more years of life, and spending explains ${(st.r2 * 100).toFixed(0)}% of the spread in life expectancy.`
    : "No data for this selection.";
  Plotly.react("fig-scatter", traces, Object.assign({}, BASE, {
    showlegend: true, legend: { orientation: "h", y: -0.18, font: { size: 10 } },
    xaxis: Object.assign({}, BASE.xaxis, { type: "log", title: "health spending per person per year (US$, log scale)",
      tickvals: [10, 30, 100, 300, 1000, 3000, 10000], ticktext: ["$10", "$30", "$100", "$300", "$1,000", "$3,000", "$10,000"] }),
    yaxis: Object.assign({}, BASE.yaxis, { title: "life expectancy at birth (years)", range: [45, 90] })
  }), CFG);
}

function drawRank() {
  const rows = currentRows().filter(r => isFinite(r[7]));
  const sorted = rows.slice().sort((a, b) => b[7] - a[7]);
  const picked = state.rank === "top" ? sorted.slice(0, 12) : sorted.slice(-12).reverse();
  if (!picked.length) {
    Plotly.react("fig-rank", [], Object.assign({}, BASE, { annotations: [{ text: "No countries in view", showarrow: false, font: { color: "#93a4b4" } }] }), CFG);
    return;
  }
  document.getElementById("cap-rank").textContent =
    `Years of life above or below what the ${state.year} fit predicts for that spending level. ` +
    `Bars are countries, not dollars: a poor country and a rich one can both beat their line.`;
  Plotly.react("fig-rank", [{
    x: picked.map(r => r[7]), y: picked.map(r => r[1]), type: "bar", orientation: "h",
    marker: { color: picked.map(r => r[7] >= 0 ? "#57c4a3" : "#f0745f") },
    text: picked.map(r => (r[7] >= 0 ? "+" : "") + r[7].toFixed(1)),
    textposition: "outside", textfont: { size: 10, color: "#93a4b4" },
    customdata: picked.map(r => [money(r[5]), r[6].toFixed(1)]),
    hovertemplate: "%{y}: %{customdata[0]} per person, %{customdata[1]} years<extra></extra>"
  }], Object.assign({}, BASE, {
    margin: { l: 150, r: 60, t: 12, b: 44 },
    xaxis: Object.assign({}, BASE.xaxis, { type: "linear", title: "years above (+) or below (-) the fit" }),
    yaxis: Object.assign({}, BASE.yaxis, { autorange: "reversed", tickfont: { size: 11 } })
  }), CFG);
}

function drawGain() {
  const years = DATA.years;
  Plotly.react("fig-gain", [
    { x: years.map(d => d.y), y: years.map(d => d.slope * Math.log10(2)), mode: "lines+markers",
      type: "scatter", name: "years per doubling", line: { color: "#57c4a3", width: 2.5 }, marker: { size: 5 },
      hovertemplate: "%{x}: +%{y:.2f} years per doubling<extra></extra>" }
  ], Object.assign({}, BASE, {
    xaxis: Object.assign({}, BASE.xaxis, { type: "linear", title: "year", tickangle: 0 }),
    yaxis: Object.assign({}, BASE.yaxis, { type: "linear", title: "years per doubling of spending", range: [2.2, 3.6] })
  }), CFG);
  const r2 = years.map(d => d.r2);
  const gain = years.map(d => d.slope * Math.log10(2));
  document.getElementById("cap-gain").textContent =
    `Fitted separately for every year. The association ran between ${Math.min(...gain).toFixed(1)} and ${Math.max(...gain).toFixed(1)} extra years ` +
    `per doubling of spending, and the fit explained between ${(Math.min(...r2) * 100).toFixed(0)}% and ${(Math.max(...r2) * 100).toFixed(0)}% of the spread across countries.`;
}

function drawTrend() {
  const years = DATA.years;
  Plotly.react("fig-trend-life", [
    { x: years.map(d => d.y), y: years.map(d => d.ml), mode: "lines+markers", type: "scatter",
      name: "median life expectancy", line: { color: "#57c4a3", width: 2.5 }, marker: { size: 5 },
      hovertemplate: "%{x}: %{y:.1f} years<extra></extra>" }
  ], Object.assign({}, BASE, {
    xaxis: Object.assign({}, BASE.xaxis, { type: "linear", title: "year", tickangle: 0 }),
    yaxis: Object.assign({}, BASE.yaxis, { type: "linear", title: "median life expectancy (years)" })
  }), CFG);
  Plotly.react("fig-trend-spend", [
    { x: years.map(d => d.y), y: years.map(d => d.ms), mode: "lines+markers", type: "scatter",
      name: "median spending", line: { color: "#4ea8de", width: 2.5 }, marker: { size: 5 },
      hovertemplate: "%{x}: $%{y:,.0f}<extra></extra>" }
  ], Object.assign({}, BASE, {
    xaxis: Object.assign({}, BASE.xaxis, { type: "linear", title: "year", tickangle: 0 }),
    yaxis: Object.assign({}, BASE.yaxis, { type: "log", title: "median spending (US$, log)",
      tickvals: [100, 200, 400, 800], ticktext: ["$100", "$200", "$400", "$800"] })
  }), CFG);
}

function render() {
  kpis();
  drawScatter();
  drawRank();
  drawGain();
  drawTrend();
}

function init() {
  document.getElementById("meta-date").textContent = DATA.meta.built;
  document.getElementById("meta-rows").textContent = DATA.meta.rows.toLocaleString();

  const regionSel = document.getElementById("ctl-region");
  regionSel.innerHTML = ["All regions"].concat(DATA.meta.regions)
    .map(r => `<option value="${r}">${r}</option>`).join("");
  const incomeSel = document.getElementById("ctl-income");
  incomeSel.innerHTML = ["All income groups"].concat(DATA.meta.incomes)
    .map(i => `<option value="${i}">${i}</option>`).join("");

  const year = document.getElementById("ctl-year");
  year.addEventListener("input", () => {
    state.year = Number(year.value);
    document.getElementById("out-year").textContent = state.year;
    render();
  });
  regionSel.addEventListener("change", () => { state.region = regionSel.value; render(); });
  incomeSel.addEventListener("change", () => { state.income = incomeSel.value; render(); });
  document.getElementById("ctl-rank").addEventListener("change", e => { state.rank = e.target.value; render(); });

  render();
}

init();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
