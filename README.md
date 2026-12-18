# What does health spending buy?

Health spending per person against life expectancy at birth, for 193 countries from 2000 to 2021,
from the World Bank's World Development Indicators. One question: **at a given level of spending, how
many years of life do countries get, and who gets the most for what they spend?**

The short answer: money buys years, but the curve flattens hard. Each doubling of spending goes with
about **2.9 more years** of life across the whole panel, and that association has weakened slightly over
time. Above roughly **$2,000 per person per year** the median country gains nothing more: the $2,000–5,000
band and the $5,000+ band both sit at **82.3 years**. The interesting variation is between countries at
the same spending level, and it is large.

Live dashboard: https://haniahendy.github.io/health-spending-dashboard/

## The data

| | |
|---|---|
| Source | World Bank World Development Indicators, [data.worldbank.org](https://data.worldbank.org) |
| Indicators | `SH.XPD.CHEX.PC.CD` current health expenditure per capita, current US$ · `SP.DYN.LE00.IN` life expectancy at birth, total years |
| Licence | CC BY 4.0 |
| Pulled | 2026-12-18 (API `lastupdated` 2026-12-16) |
| Raw rows | 5,852 per indicator (266 economies including regional and income aggregates, 2000–2021) |
| Snapshot | `raw_spend.json` sha256 `daa5f63ff3166de3`, `raw_life.json` sha256 `a0c8102e50287cde`, `raw_countries.json` sha256 `c9acf3932785191a` |
| Country-years kept | **4,154** |
| Countries | **193** |
| Years | 2000–2021 (22) |
| Rows per year | 184 (2000) to 193 (2019–2020) |

The raw files are not committed (2.8 MB). `src/fetch.py` downloads them from the World Bank API and
prints each file's row count and checksum.

## What the pipeline does

1. `src/fetch.py` — pulls the two indicators and the country metadata from the World Bank API, records
   row counts and checksums in `data/snapshot.json`, and warns if a file's row count changes.
2. `src/clean.py` — drops the World Bank's own aggregates (regions, income groups, "World"), keeps only
   economies with a three-letter ISO code and a real region, requires both numbers to be present, and
   checks for duplicate country-years, non-positive spending and impossible life expectancy. One real
   data quirk is excluded and reported: the World Bank lists 14.7 years for the Central African Republic
   in 2009, which is below the 25-year floor this pipeline uses.
3. `src/build.py` — fits life expectancy against log10 spending **separately for each year**, stores the
   slope, intercept, R² and each country's residual, then writes `dashboard/index.html` with plotly.js
   inlined, so the page makes no network requests at all.
4. `src/report_numbers.py` — prints every number quoted in this README.

The page ships the 4,154 rows themselves, not only aggregates, so the year slider, region filter and
income filter all run in the browser and every point can be hovered for its country, spending, life
expectancy and residual. `tests/test_pipeline.py` checks the panel against the payload and checks that
each year's fit really does have residuals that sum to zero.

## Findings

**The fit.** Pooled across all country-years, life expectancy rises **9.59 years per decade of spending**,
which is **+2.89 years per doubling**, with an R² of **0.665**. Fitted year by year, the association ran
from **3.04 years per doubling in 2000** down to **2.66 in 2021**, and the fit explained between **61%**
and **71%** of the cross-country spread depending on the year. So spending is a strong but partial
explanation, and its grip has loosened slightly.

**The curve flattens** (2021, by spending band):

| Spending per person | Countries | Median life expectancy | Range |
|---|---|---|---|
| $0–100 | 51 | 63.0 | 40.3–72.4 |
| $100–500 | 58 | 70.3 | 54.2–77.6 |
| $500–2,000 | 48 | 73.8 | 61.3–81.1 |
| $2,000–5,000 | 16 | 82.3 | 76.9–84.4 |
| $5,000–20,000 | 19 | 82.3 | 76.3–85.1 |

Countries spending over $4,000 (24 of them) have a median of **82.4 years**; countries spending under
$200 (65 of them) have a median of **64.5 years**. But the last two bands are identical, and the
$5,000+ band has a *wider* spread than the one below it. More money stops buying years well before the
top of the scale.

**Who beats their spending level** (2021 residuals, years above or below the fit):

| Country | Spending | Life expectancy | Residual |
|---|---|---|---|
| Sri Lanka | $203 | 76.3 | +8.0 |
| Bangladesh | $56 | 71.1 | +7.8 |
| Kyrgyz Republic | $73 | 71.9 | +7.6 |
| Thailand | $364 | 77.6 | +7.1 |
| Algeria | $209 | 75.2 | +6.8 |
| Viet Nam | $168 | 74.1 | +6.6 |
| Lebanon | $190 | 73.7 | +5.6 |
| China | $670 | 78.1 | +5.3 |

At the other end: Central African Republic −22.3, Nauru (listed as "Naoero") −14.9, Lesotho −11.9,
Eswatini −11.5, Nigeria −11.3, Namibia −10.5, South Africa −10.4, Botswana −8.4.

**The rich-country surprise.** The United States spends the most of any country in the panel, **$12,080**
per person, and gets **76.3 years**: **7.6 years below** what the fit predicts for that spending.
Switzerland, at $11,198, gets 83.8 years. Japan gets 84.4 years for $4,844, and Monaco has the highest
life expectancy in the panel at 85.1.

**The long view.** Median spending across countries rose from **$100** in 2000 to **$422** in 2021, a
factor of 4.2. Median life expectancy rose from **69.9** to **72.9** by 2019 (+3.02 years), then fell to
**71.4** by 2021 (**−1.57 years** in the two COVID years) while spending kept climbing. That gap between
a rising line and a falling one is the clearest thing on the page.

## Limits

- **Spending is in current US$**, not purchasing power parity, and not adjusted for inflation. A country's
  number moves when its exchange rate moves. Cross-country levels are therefore noisier than the shape of
  the curve, which is why the x-axis is logarithmic and the claims are about doublings.
- **This is descriptive, not causal.** The fit says what countries at a given spending level achieve. It
  does not say that adding money to a health system buys years, and the flattening is consistent with
  several explanations (diminishing returns, but also that rich countries spend on things other than
  life expectancy).
- **Life expectancy at birth is one number for a whole health system.** It ignores quality of life,
  morbidity, and how the years are distributed within a country.
- **Residuals are not medals.** Syria's +9.3 in 2021 comes from a collapsed spending figure during the
  war against a life-expectancy estimate that has not fallen as far; Nauru's −14.9 reflects a tiny
  population with a specific health crisis. Read the ranking as a prompt to look, not as a verdict.
- **2020 and 2021 are COVID years** and are not comparable to the rest; the panel ends there, so nothing
  here describes the recovery.
- **Coverage is uneven**: 184 countries in 2000, 192–193 later, and small states enter and leave the
  panel. Medians are across whatever countries report in each year, so part of any year-to-year move is
  composition.

## Running it

```bash
python3 src/fetch.py          # World Bank API -> data/raw_*.json + snapshot.json
python3 src/clean.py          # 5,852 rows per indicator -> 4,154 country-years
python3 src/build.py          # per-year fits -> dashboard/index.html
python3 src/report_numbers.py # every number quoted above
python3 tests/test_pipeline.py
```

Requires pandas, numpy and plotly.

## Licence

Code: MIT (see `LICENSE`). Data: CC BY 4.0, World Bank World Development Indicators, attributed above.
