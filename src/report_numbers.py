"""Print every number the README quotes. Run: python3 src/report_numbers.py"""
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def fit(part):
    x = np.log10(part["spend"].values)
    y = part["life"].values
    slope, intercept = np.polyfit(x, y, 1)
    resid = y - (slope * x + intercept)
    ss_res = float((resid ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return slope, intercept, 1 - ss_res / ss_tot, resid


def main():
    panel = pd.read_csv(DATA / "panel.csv")
    snap = json.loads((DATA / "snapshot.json").read_text())

    print("== coverage ==")
    print(f"country-years: {len(panel):,}")
    print(f"countries: {panel['iso3'].nunique()}")
    print(f"years: {panel['year'].min()}-{panel['year'].max()} ({panel['year'].nunique()})")
    print(f"rows per year: min {panel.groupby('year').size().min()}, max {panel.groupby('year').size().max()}")
    print(f"regions: {panel['region'].nunique()}, income groups: {panel['income'].nunique()}")
    for name, info in snap.items():
        print(f"raw {name}: {info['rows']:,} rows, sha256 {info['sha256_16']}, last updated {info['lastupdated']}")

    print("\n== pooled fit (all country-years) ==")
    slope, icpt, r2, _ = fit(panel)
    print(f"slope: {slope:.3f} years per decade of spending")
    print(f"years per doubling of spending: {slope * np.log10(2):.3f}")
    print(f"R2: {r2:.4f}")

    print("\n== by year ==")
    print("year   n   slope  yrs/doubling   R2   median spend  median life")
    for year, part in panel.groupby("year"):
        s, i2, r, _ = fit(part)
        print(f"{year} {len(part):4d} {s:7.3f} {s*np.log10(2):12.3f} {r:6.3f} "
              f"{part['spend'].median():13,.0f} {part['life'].median():12.2f}")

    print("\n== the long view ==")
    for year in [2000, 2010, 2019, 2020, 2021]:
        part = panel[panel["year"] == year]
        print(f"{year}: median life {part['life'].median():.2f}, median spend ${part['spend'].median():,.0f}, "
              f"{len(part)} countries")
    a = panel[panel["year"] == 2000]["life"].median()
    b = panel[panel["year"] == 2019]["life"].median()
    c = panel[panel["year"] == 2021]["life"].median()
    print(f"median life 2000->2019: {b-a:+.2f} years")
    print(f"median life 2019->2021: {c-b:+.2f} years")
    sa = panel[panel["year"] == 2000]["spend"].median()
    sb = panel[panel["year"] == 2021]["spend"].median()
    print(f"median spend 2000->2021: ${sa:,.0f} -> ${sb:,.0f} (x{sb/sa:.2f})")

    print("\n== 2021 residuals ==")
    part = panel[panel["year"] == 2021].copy()
    s, i2, r, resid = fit(part)
    part["resid"] = resid
    print(f"n {len(part)}, slope {s:.3f}, R2 {r:.3f}")
    print("top 10 above their spending level:")
    for row in part.nlargest(10, "resid").itertuples():
        print(f"  {row.name:<28} ${row.spend:>8,.0f}  life {row.life:5.1f}  resid {row.resid:+.1f}")
    print("bottom 10:")
    for row in part.nsmallest(10, "resid").itertuples():
        print(f"  {row.name:<28} ${row.spend:>8,.0f}  life {row.life:5.1f}  resid {row.resid:+.1f}")

    print("\n== named cases (2021) ==")
    for name in ["United States", "Switzerland", "Japan", "China", "Sri Lanka", "Bangladesh",
                 "Nigeria", "India", "Cuba", "Costa Rica", "Syrian Arab Republic"]:
        row = part[part["name"] == name]
        if len(row):
            r0 = row.iloc[0]
            print(f"  {name:<24} ${r0.spend:>8,.0f}  life {r0.life:5.1f}  resid {r0.resid:+.1f}")

    print("\n== spending bands (2021) ==")
    bands = [(0, 100), (100, 500), (500, 2000), (2000, 5000), (5000, 20000)]
    for lo, hi in bands:
        band = part[(part["spend"] >= lo) & (part["spend"] < hi)]
        if len(band):
            print(f"  ${lo:,}-${hi:,}: {len(band):3d} countries, median life {band['life'].median():.1f}, "
                  f"range {band['life'].min():.1f}-{band['life'].max():.1f}")

    print("\n== extremes ==")
    rich = part[part["spend"] > 4000]
    poor = part[part["spend"] < 200]
    print(f"spending over $4,000: {len(rich)} countries, median life {rich['life'].median():.1f}")
    print(f"spending under $200: {len(poor)} countries, median life {poor['life'].median():.1f}")
    print(f"highest spend: {part.nlargest(1,'spend').iloc[0]['name']} ${part['spend'].max():,.0f}")
    print(f"highest life: {part.nlargest(1,'life').iloc[0]['name']} {part['life'].max():.1f}")


if __name__ == "__main__":
    main()
