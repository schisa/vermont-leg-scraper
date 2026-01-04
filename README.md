# Vermont Legislature Scraper

This is a small Python script that scrapes the current (2025–2026) Vermont Legislature roster and writes the results to a CSV file.

The script:
- Uses the same JSON endpoints that the legislature site itself uses to populate its "All Representatives" and "All Senators" tables.
- Fetches every member's individual profile page to normalize fields like committees and mailing address.
- Writes a tidy CSV you can use for analysis, mail merges, or other projects.

## Data sources

All data comes from the public Vermont Legislature site:
- Listing endpoints (used by the site's DataTables JS):
  - `https://legislature.vermont.gov/people/loadAll/2026/House`
  - `https://legislature.vermont.gov/people/loadAll/2026/Senate`
- Detail pages for each legislator (one per member), e.g.:
  - `https://legislature.vermont.gov/people/single/2026/37362`

The script respects `robots.txt` for the site. As of early 2026, only certain `/bill/...` endpoints are disallowed for automated agents; the `/people/...` endpoints used here are allowed.

## Output

Running the scraper produces a file named:

- `vermont_legislators_2025_2026.csv`

Columns:
- `Name`
- `Role` (Representative or Senator)
- `District`
- `Party`
- `Seat Number`
- `Email` (falls back to Home/Work Email where the generic Email field is empty)
- `Phone`
- `Mailing Address`
- `Committees` (semicolon-separated list)

## Requirements

- Python 3.11+ (tested with whatever is in your virtualenv)
- `requests`
- `beautifulsoup4`

You can install dependencies into a virtual environment with:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install requests beautifulsoup4
```

## Usage

From the project root:

```bash
source .venv/bin/activate
python vt_leg_scrape.py
```

The script will:
1. Fetch House and Senate member lists from the JSON `loadAll` endpoints.
2. For each member, fetch their individual profile page.
3. Parse contact info, district, party, and committees.
4. Write all rows to `vermont_legislators_2025_2026.csv`.

You'll see progress logging in the terminal, including how many links were found in each chamber and how many rows were written.

## Throttling & etiquette

To avoid hammering the site, the script:
- Reuses a single `requests.Session` with a custom `User-Agent`.
- Sleeps briefly between member requests (`SLEEP_SECONDS` in `vt_leg_scrape.py`).

If you run this often or at scale, consider:
- Increasing the sleep interval.
- Caching responses locally.

## Adapting to future sessions

`YEAR_SEGMENT` in `vt_leg_scrape.py` is currently set to `"2026"` for the 2025–2026 biennium. For a future session, you'll likely need to update:

- `YEAR_SEGMENT`
- The output CSV filename

and confirm that the `loadAll` endpoints still exist and use the same structure:

- `/people/loadAll/<YEAR_SEGMENT>/House`
- `/people/loadAll/<YEAR_SEGMENT>/Senate`

## License

MIT or similar permissive license of your choice.
