#!/usr/bin/env python3
"""Convert the legislator CSV to JSON for the static site.

Usage (from project root):
    python scripts/csv_to_json.py

Reads:  vermont_legislators_2025_2026.csv
Writes: docs/data.json
        docs/index.html  (injects inline data for file:// preview)
"""

import csv
import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_ROOT / "vermont_legislators_2025_2026.csv"
JSON_PATH = PROJECT_ROOT / "docs" / "data.json"
HTML_PATH = PROJECT_ROOT / "docs" / "index.html"

# Markers that bracket the inline data block in index.html
INLINE_START = "// __INLINE_DATA_START__"
INLINE_END = "// __INLINE_DATA_END__"


def main() -> None:
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    # Write standalone JSON file (used when served over HTTP)
    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(rows)} records to {JSON_PATH}")

    # Inject inline data into index.html (used for file:// preview)
    if HTML_PATH.exists():
        html = HTML_PATH.read_text(encoding="utf-8")
        inline_block = (
            f"{INLINE_START}\n"
            f"    window.__INLINE_DATA = {json.dumps(rows, ensure_ascii=False)};\n"
            f"    {INLINE_END}"
        )
        pattern = re.compile(
            re.escape(INLINE_START) + r".*?" + re.escape(INLINE_END),
            re.DOTALL,
        )
        if pattern.search(html):
            html = pattern.sub(inline_block, html)
        else:
            # First run — insert the block right before loadData()
            html = html.replace(
                "    async function loadData()",
                f"    {inline_block}\n\n    async function loadData()",
            )
        HTML_PATH.write_text(html, encoding="utf-8")
        print(f"Injected inline data into {HTML_PATH}")


if __name__ == "__main__":
    main()
