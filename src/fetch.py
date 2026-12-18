"""Download the two World Bank indicators and the country metadata.

Source: World Bank World Development Indicators, CC BY 4.0.
  SH.XPD.CHEX.PC.CD  current health expenditure per capita, current US$
  SP.DYN.LE00.IN     life expectancy at birth, total years
Run: python3 src/fetch.py [--force]
"""
import argparse
import hashlib
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BASE = "https://api.worldbank.org/v2"
YEARS = "2000:2021"
SOURCES = {
    "raw_spend.json": f"{BASE}/country/all/indicator/SH.XPD.CHEX.PC.CD?format=json&per_page=20000&date={YEARS}",
    "raw_life.json": f"{BASE}/country/all/indicator/SP.DYN.LE00.IN?format=json&per_page=20000&date={YEARS}",
    "raw_countries.json": f"{BASE}/country?format=json&per_page=400",
}
EXPECTED = {"raw_spend.json": 5852, "raw_life.json": 5852, "raw_countries.json": 296}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    stamps = {}
    for name, url in SOURCES.items():
        path = DATA / name
        if args.force or not path.exists():
            print(f"downloading {name}")
            urllib.request.urlretrieve(url, path)
        payload = json.loads(path.read_text())
        if not isinstance(payload, list) or len(payload) < 2:
            print(f"ERROR: {name} is not a paged World Bank response", file=sys.stderr)
            return 1
        rows = len(payload[1])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        stamps[name] = {"rows": rows, "sha256_16": digest, "lastupdated": payload[0].get("lastupdated") if isinstance(payload[0], dict) else None}
        print(f"{name}: {rows:,} rows, sha256 {digest}, last updated {stamps[name]['lastupdated']}")
        if rows != EXPECTED[name]:
            print(f"WARNING: expected {EXPECTED[name]:,} rows in {name}", file=sys.stderr)
    (DATA / "snapshot.json").write_text(json.dumps(stamps, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
