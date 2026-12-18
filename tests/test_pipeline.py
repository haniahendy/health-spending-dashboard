"""Checks on the cleaned panel and the built page. Run: python3 tests/test_pipeline.py"""
import json
import pathlib
import re

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
PANEL = ROOT / "data" / "panel.csv"
PAGE = ROOT / "dashboard" / "index.html"
REGIONS = {"East Asia & Pacific", "Europe & Central Asia", "Latin America & Caribbean",
           "Middle East, North Africa, Afghanistan & Pakistan", "North America", "South Asia", "Sub-Saharan Africa"}


def check(name, condition, detail=""):
    if not condition:
        raise SystemExit(f"FAIL {name} {detail}")
    print(f"ok   {name} {detail}")


def main():
    panel = pd.read_csv(PANEL)
    check("row count", len(panel) == 4154, f"{len(panel):,} country-years")
    check("countries", panel["iso3"].nunique() == 193)
    check("years", panel["year"].min() == 2000 and panel["year"].max() == 2021)
    check("one row per country-year", not panel.duplicated(["iso3", "year"]).any())
    check("only real economies", set(panel["region"]) <= REGIONS, f"{sorted(set(panel['region']))}")
    check("no blanks", panel[["spend", "life", "region", "income"]].notna().all().all())
    check("life expectancy plausible", panel["life"].between(25, 90).all(),
          f"{panel['life'].min():.1f}-{panel['life'].max():.1f}")
    check("spending positive", (panel["spend"] > 0).all())
    check("iso3 codes look right", panel["iso3"].str.len().eq(3).all())

    html = PAGE.read_text(encoding="utf-8")
    check("page built", len(html) > 1_000_000, f"{len(html)/1e6:.2f} MB")
    check("no network assets", "<script src=" not in html and "<link rel=\"stylesheet\"" not in html)

    match = re.search(r"const DATA = (\{.*?\});\n", html, re.S)
    check("payload present", match is not None)
    data = json.loads(match.group(1))
    check("payload rows reconcile", len(data["rows"]) == len(panel))
    check("payload years reconcile", sum(y["n"] for y in data["years"]) == len(panel))
    for y in data["years"]:
        part = panel[panel["year"] == y["y"]]
        check(f"{y['y']} count", len(part) == y["n"])

    for year, part in panel.groupby("year"):
        x = np.log10(part["spend"].values)
        slope, intercept = np.polyfit(x, part["life"].values, 1)
        resid = part["life"].values - (slope * x + intercept)
        check(f"{year} residuals sum to zero", abs(resid.sum()) < 1e-6, f"{resid.sum():.2e}")

    own = html[:html.index("<script>")].lower()
    for banned in ["instinct", "claude", "openai", "anthropic", "assistant"]:
        check(f"no branding: {banned}", banned not in own)
    print("\nall checks passed")


if __name__ == "__main__":
    main()
