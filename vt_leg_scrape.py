import csv
import re
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://legislature.vermont.gov"
SESSION = requests.Session()
SESSION.headers.update(
    {
        # You can customize this if you want
        "User-Agent": "VermontLegislatureScraper/1.0 (+https://example.com/contact)",
    }
)

YEAR_SEGMENT = "2026"  # 2025-2026 session uses 2026 in these URLs
SLEEP_SECONDS = 0.5    # politeness delay between member requests


def get_member_links(chamber: str) -> list[str]:
    """Return a sorted list of absolute URLs for each member in that chamber.

    The public "All Representatives/Senators" pages are now populated via a
    JSON endpoint used by DataTables JS, rather than static <a> tags.

    We call that endpoint directly at
      /people/loadAll/<YEAR_SEGMENT>/<chamber>
    and then construct detail-page URLs using the PersonID value.

    chamber: "House" or "Senate"
    """
    # Use the same JSON feed the site uses to populate the listing table.
    json_url = f"{BASE_URL}/people/loadAll/{YEAR_SEGMENT}/{chamber}"
    print(f"Fetching member JSON for {chamber}: {json_url}")
    resp = SESSION.get(json_url, timeout=20)
    resp.raise_for_status()

    data = resp.json()
    records = data.get("data", [])

    links = set()
    for rec in records:
        person_id = rec.get("PersonID")
        if not person_id:
            continue
        # Individual member pages still live at /people/single/<YEAR_SEGMENT>/<PersonID>
        href = f"/people/single/{YEAR_SEGMENT}/{person_id}"
        full_url = urljoin(BASE_URL, href)
        links.add(full_url)

    links = sorted(links)
    print(f"Found {len(links)} {chamber} member links via JSON feed")
    return links


def parse_committees(soup: BeautifulSoup) -> str:
    """Extract committees as a '; '-separated string.

    Looks for the 'Committees' label and collects list items below it.
    """
    committees: list[str] = []

    # Find the "Committees" label, often in a <dt> or maybe a heading
    dt_candidates = soup.find_all(["dt", "h3", "h4"])
    committees_dd = None

    for dt in dt_candidates:
        label = dt.get_text(strip=True)
        if label.startswith("Committees"):
            # Most likely dt/dd structure
            sib = dt.find_next_sibling()
            # Skip whitespace / newlines
            while sib is not None and getattr(sib, "name", None) is None:
                sib = sib.next_sibling
            committees_dd = sib
            break

    if committees_dd is None:
        return ""

    # Prefer list items
    for li in committees_dd.find_all("li"):
        text = " ".join(li.stripped_strings)
        if text:
            committees.append(text)

    # Fallback: just take link texts if no <li>
    if not committees:
        for a in committees_dd.find_all("a"):
            text = a.get_text(strip=True)
            if text:
                committees.append(text)

    # Last resort: whole text block
    if not committees:
        text = " ".join(committees_dd.stripped_strings)
        if text:
            committees.append(text)

    return "; ".join(committees)


def parse_member(member_url: str) -> dict:
    """Parse an individual member page and return a dict for the CSV row."""
    print(f"  Fetching member: {member_url}")
    resp = SESSION.get(member_url, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Role + Name from <h1>, e.g. "Representative Angela Arsenault"
    h1 = soup.find("h1")
    if h1:
        title_text = h1.get_text(strip=True)
    else:
        title_text = ""

    role = ""
    name = title_text

    for possible_role in ("Representative", "Senator"):
        prefix = possible_role + " "
        if title_text.startswith(prefix):
            role = possible_role
            name = title_text[len(prefix):].strip()
            break

    # Generic extraction from <dt>/<dd> pairs
    detail_map: dict[str, str] = {}
    for dt in soup.find_all("dt"):
        label = dt.get_text(strip=True).rstrip(":")
        dd = dt.find_next_sibling("dd")
        if dd:
            value = " ".join(dd.stripped_strings)
            detail_map[label] = value

    district = detail_map.get("District", "")
    party = detail_map.get("Party", "")
    seat_number = detail_map.get("Seat Number", "")

    # Prefer the generic Email field, but fall back to home/work email
    email = detail_map.get("Email", "")
    home_email = detail_map.get("Home Email", "")
    work_email = detail_map.get("Work Email", "")
    if not email:
        email = home_email or work_email

    phone = detail_map.get("Phone", "")

    # Mailing address might be labeled "Mailing Address" or similar
    mailing_address = detail_map.get("Mailing Address", "")

    committees = parse_committees(soup)

    return {
        "Name": name,
        "Role": role,
        "District": district,
        "Party": party,
        "Seat Number": seat_number,
        "Email": email,
        "Phone": phone,
        "Mailing Address": mailing_address,
        "Committees": committees,
    }


def main() -> None:
    all_rows: list[dict] = []

    for chamber in ("House", "Senate"):
        member_links = get_member_links(chamber)
        total = len(member_links)
        for i, url in enumerate(member_links, start=1):
            print(f"[{chamber}] {i}/{total}")
            try:
                row = parse_member(url)
                all_rows.append(row)
            except Exception as e:  # noqa: BLE001
                # Don't crash the whole run if one page is odd
                print(f"    Error parsing {url}: {e}")
            time.sleep(SLEEP_SECONDS)

    output_filename = "vermont_legislators_2025_2026.csv"
    fieldnames = [
        "Name",
        "Role",
        "District",
        "Party",
        "Seat Number",
        "Email",
        "Phone",
        "Mailing Address",
        "Committees",
    ]

    print(f"Writing {len(all_rows)} rows to {output_filename}")
    with open(output_filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print("Done.")


if __name__ == "__main__":
    main()