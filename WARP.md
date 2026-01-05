# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project overview

This repository is a single-purpose Python script that scrapes the current Vermont Legislature roster (2025–2026 biennium) and writes a tidy CSV file (`vermont_legislators_2025_2026.csv`).

All data is fetched from public `https://legislature.vermont.gov` endpoints under `/people/...`, using the same JSON feeds and detail pages that power the official "All Representatives" and "All Senators" listings.

## Environment & setup

- Python version: 3.11+ (any modern 3.x should work; see `README.md`).
- Dependencies are listed in `requirements.txt` (`requests`, `beautifulsoup4`).

Recommended setup from the project root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

If you prefer not to use a virtualenv, you can install directly into your environment with:

```bash
pip install -r requirements.txt
```

## Running the scraper

From the project root, with dependencies installed:

```bash
source .venv/bin/activate  # optional but recommended
python vt_leg_scrape.py
```

Behavior:
- Fetches House and Senate member lists from:
  - `/people/loadAll/2026/House`
  - `/people/loadAll/2026/Senate`
- For each member, requests their individual profile page under `/people/single/2026/<PersonID>`.
- Parses key fields (name, role, district, party, seat number, email, phone, mailing address, committees).
- Writes all rows to `vermont_legislators_2025_2026.csv`.

There are currently no tests, linters, or auxiliary commands defined in this repo (no `Makefile`, `pyproject.toml`, etc.), so the main development command is simply running `vt_leg_scrape.py` as above.

## High-level code structure

The core logic lives entirely in `vt_leg_scrape.py`:

- **Global configuration & HTTP session**
  - `BASE_URL`: `"https://legislature.vermont.gov"`.
  - `SESSION`: a shared `requests.Session` with a custom `User-Agent` string. All network calls go through this session; if you add new requests, prefer reusing it.
  - `YEAR_SEGMENT`: currently `"2026"` to target the 2025–2026 biennium. This value is baked into both the list and detail endpoints and into the profile URLs.
  - `SLEEP_SECONDS`: politeness delay between individual member requests. If you make the scraper more aggressive or add new network calls, consider increasing this delay rather than reducing it.

- **Member list retrieval** — `get_member_links(chamber: str) -> list[str]`
  - Accepts `"House"` or `"Senate"`.
  - Calls the JSON listing endpoint at `/people/loadAll/{YEAR_SEGMENT}/{chamber}` (the same feed consumed by the site's DataTables UI).
  - Extracts each member's `PersonID` from the JSON payload and constructs canonical detail-page URLs under `/people/single/{YEAR_SEGMENT}/{PersonID}`.
  - Returns a sorted list of absolute URLs and logs how many links were discovered per chamber.

- **Committee parsing** — `parse_committees(soup: BeautifulSoup) -> str`
  - Given a BeautifulSoup representation of a detail page, finds the "Committees" section.
  - Searches multiple tag types (`<dt>`, `<h3>`, `<h4>`) to be resilient to markup changes.
  - Prefers list items (`<li>`) when present; falls back to link text, then to the entire text block.
  - Returns a semicolon-separated string of committee names for inclusion in the CSV.

- **Member detail parsing** — `parse_member(member_url: str) -> dict`
  - Fetches the HTML for an individual member page via the shared `SESSION`.
  - Extracts role and name from the `<h1>` element (e.g., "Representative Jane Doe" → role `Representative`, name `Jane Doe`).
  - Walks `<dt>/<dd>` pairs to normalize fields into a `detail_map` keyed by label text.
  - Pulls out:
    - `District`
    - `Party`
    - `Seat Number`
    - `Email` (with fallback to `Home Email` or `Work Email` when `Email` is missing)
    - `Phone`
    - `Mailing Address`
  - Delegates committee handling to `parse_committees`.
  - Returns a dict shaped exactly like the CSV fieldnames.

- **Script entry point** — `main()`
  - Iterates over both chambers (`"House"`, `"Senate"`).
  - For each chamber, uses `get_member_links` to build the list of detail URLs, then loops through them with simple progress logging and throttling via `time.sleep(SLEEP_SECONDS)`.
  - Wraps each `parse_member` call in a broad `try/except` so that a single malformed or failing page does not abort the entire run.
  - Accumulates all parsed rows in memory and writes them to `vermont_legislators_2025_2026.csv` using `csv.DictWriter` with a fixed `fieldnames` ordering.

The `if __name__ == "__main__": main()` guard at the bottom allows the file to be imported in the future (for tests or alternative frontends) without executing a full scrape.

## Session updates & future adaptations

Key places to change when adapting this script to a future biennium:

- Update `YEAR_SEGMENT` in `vt_leg_scrape.py` to match the new session segment used in the site's URLs.
- Update the output filename in `main()` (`output_filename = "vermont_legislators_2025_2026.csv"`) to reflect the new years.
- Confirm that the `loadAll` endpoints and `/people/single/...` detail pages still exist and retain a compatible schema before relying on automated runs.

If you extend the scraper (e.g., additional fields, alternative output formats, CLI arguments), keep the existing flow in mind:
- `get_member_links` is the single source of truth for which members to visit.
- `parse_member` owns the structure of a "row"; new scraped fields should usually start there.
- `main` is currently responsible only for orchestration and I/O; prefer to keep heavy parsing logic in helpers so it remains readable.