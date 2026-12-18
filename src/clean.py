"""Merge spending and life expectancy into one row per country-year.

Drops World Bank aggregates (regions, income groups, "World"), keeps only
economies with a real ISO-3 code and a region, and requires both numbers to
be present before a row is kept.

Run: python3 src/clean.py
"""
import json
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def load_indicator(name: str) -> pd.DataFrame:
    payload = json.loads((DATA / name).read_text())
    rows = []
    for item in payload[1]:
        rows.append({
            "iso3": item.get("countryiso3code") or "",
            "name": item["country"]["value"],
            "year": int(item["date"]),
            "value": item["value"],
        })
    return pd.DataFrame(rows)


def clean() -> pd.DataFrame:
    spend = load_indicator("raw_spend.json").rename(columns={"value": "spend"})
    life = load_indicator("raw_life.json").rename(columns={"value": "life"})
    meta = pd.DataFrame([
        {
            "iso3": c["id"],
            "name": c["name"],
            "region": c["region"]["value"].strip(),
            "income": c["incomeLevel"]["value"].strip(),
        }
        for c in json.loads((DATA / "raw_countries.json").read_text())[1]
    ])

    countries = meta[~meta["region"].isin(["Aggregates", ""]) & (meta["iso3"].str.len() == 3)]
    merged = spend.merge(life[["iso3", "year", "life"]], on=["iso3", "year"], how="inner")
    merged = merged.merge(countries[["iso3", "region", "income"]], on="iso3", how="inner")
    merged = merged.dropna(subset=["spend", "life"])
    merged = merged[merged["spend"] > 0]
    merged = merged[["iso3", "name", "region", "income", "year", "spend", "life"]]
    merged = merged.sort_values(["year", "iso3"]).reset_index(drop=True)

    if merged.duplicated(["iso3", "year"]).any():
        raise SystemExit("duplicate country-year rows")
    # One real data quirk: the World Bank reports 14.7 years for the Central
    # African Republic in 2009. Values under 25 years are treated as unusable
    # and counted, not silently dropped.
    implausible = merged[merged["life"] < 25]
    if len(implausible):
        print(f"excluding {len(implausible)} row(s) with life expectancy under 25 years:")
        for r in implausible.itertuples():
            print(f"  {r.name} {r.year}: {r.life:.2f} years")
        merged = merged[merged["life"] >= 25]
    if not merged["life"].between(25, 90).all():
        raise SystemExit("life expectancy outside a plausible range after cleaning")
    if not (merged["spend"] > 0).all():
        raise SystemExit("non-positive spending")

    merged.to_csv(DATA / "panel.csv", index=False)
    print(f"wrote data/panel.csv: {len(merged):,} country-years, "
          f"{merged['iso3'].nunique()} countries, {merged['year'].min()}-{merged['year'].max()}")
    print(f"spend median ${merged['spend'].median():,.0f}, life median {merged['life'].median():.1f} years")
    return merged


if __name__ == "__main__":
    clean()
