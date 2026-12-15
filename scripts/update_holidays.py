#!/usr/bin/env python3
"""Fetch official Korean public holidays from data.go.kr (KASI SpcdeInfoService)
and update holidays.json only when real holiday data changes."""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API_URL = "https://apis.data.go.kr/B090041/openapi/service/SpcdeInfoService/getRestDeInfo"
FIRST_YEAR = 2026
MIN_SUPPORTED_LAST_YEAR = 2031
LOOKAHEAD_YEARS = 5
MIN_FULL_YEAR_HOLIDAYS = 10
KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
HOLIDAYS_PATH = ROOT / "holidays.json"


def fetch_year(service_key: str, year: int) -> dict[str, list[str]]:
    params = urllib.parse.urlencode(
        {
            "serviceKey": service_key,
            "solYear": str(year),
            "numOfRows": "100",
            "_type": "json",
        }
    )
    url = f"{API_URL}?{params}"
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
            payload = json.loads(raw)
            header = payload.get("response", {}).get("header", {})
            result_code = str(header.get("resultCode", ""))
            if result_code != "00":
                raise RuntimeError(
                    f"API error for {year}: code={result_code}, msg={header.get('resultMsg')}"
                )
            body = payload.get("response", {}).get("body", {})
            items_container = body.get("items")
            if not isinstance(items_container, dict):
                return {}
            raw_items = items_container.get("item")
            if raw_items is None:
                return {}
            if isinstance(raw_items, dict):
                items = [raw_items]
            elif isinstance(raw_items, list):
                items = raw_items
            else:
                return {}

            by_date: dict[str, list[str]] = {}
            for item in items:
                if str(item.get("isHoliday", "")).upper() != "Y":
                    continue
                locdate = str(item.get("locdate", "")).strip()
                name = str(item.get("dateName", "")).strip()
                if len(locdate) != 8 or not locdate.isdigit() or not name:
                    continue
                iso_date = f"{locdate[0:4]}-{locdate[4:6]}-{locdate[6:8]}"
                names = by_date.setdefault(iso_date, [])
                if name not in names:
                    names.append(name)
            return by_date
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(attempt * 2)
    raise RuntimeError(f"Failed to fetch holidays for {year} after 3 attempts: {last_error}")


def load_existing() -> dict:
    if not HOLIDAYS_PATH.exists():
        return {
            "version": 1,
            "firstYear": FIRST_YEAR,
            "lastYear": MIN_SUPPORTED_LAST_YEAR,
            "updatedAt": "",
            "holidays": [],
        }
    return json.loads(HOLIDAYS_PATH.read_text(encoding="utf-8"))


def main() -> int:
    service_key = os.environ.get("DATA_GO_KR_SERVICE_KEY", "").strip()
    if not service_key:
        print("ERROR: DATA_GO_KR_SERVICE_KEY is not set.", file=sys.stderr)
        return 1

    now_kst = datetime.now(KST)
    current_year = max(FIRST_YEAR, now_kst.year)
    today_iso = now_kst.strftime("%Y-%m-%d")

    existing = load_existing()
    existing_version = int(existing.get("version", 1))
    existing_last_year = int(existing.get("lastYear", MIN_SUPPORTED_LAST_YEAR))

    merged: dict[str, str] = {}
    for entry in existing.get("holidays", []):
        date_str = str(entry.get("date", "")).strip()
        name = str(entry.get("name", "")).strip()
        if date_str and name:
            merged[date_str] = name

    fetched_full_years: list[int] = []
    target_years = list(range(current_year, current_year + LOOKAHEAD_YEARS + 1))
    for year in target_years:
        try:
            year_data = fetch_year(service_key, year)
        except Exception as exc:
            if year == current_year:
                print(f"ERROR: Current year ({year}) fetch failed: {exc}", file=sys.stderr)
                return 1
            print(f"WARN: Skipping {year} due to fetch error: {exc}", file=sys.stderr)
            continue

        if year == current_year and len(year_data) < MIN_FULL_YEAR_HOLIDAYS:
            print(
                f"ERROR: Current year ({year}) returned too few holidays ({len(year_data)}); aborting.",
                file=sys.stderr,
            )
            return 1

        if not year_data:
            print(f"INFO: No published holiday items yet for {year}; keeping existing entries.")
            continue

        print(f"INFO: Fetched {len(year_data)} holiday dates for {year}.")
        prefix = f"{year}-"
        for existing_date in [d for d in merged if d.startswith(prefix)]:
            del merged[existing_date]
        for date_str, names in year_data.items():
            merged[date_str] = "·".join(names)
        if len(year_data) >= MIN_FULL_YEAR_HOLIDAYS:
            fetched_full_years.append(year)

    new_holidays = [
        {"date": date_str, "name": merged[date_str]}
        for date_str in sorted(merged.keys())
    ]
    new_last_year = max(
        [MIN_SUPPORTED_LAST_YEAR, existing_last_year, *fetched_full_years]
    )

    old_holidays = [
        {"date": str(item.get("date", "")).strip(), "name": str(item.get("name", "")).strip()}
        for item in existing.get("holidays", [])
        if item.get("date") and item.get("name")
    ]
    old_holidays.sort(key=lambda item: item["date"])

    if new_holidays == old_holidays and new_last_year == existing_last_year:
        print(f"INFO: No holiday changes detected (v{existing_version}, ~{existing_last_year}).")
        return 0

    new_version = existing_version + 1
    output = {
        "version": new_version,
        "firstYear": FIRST_YEAR,
        "lastYear": new_last_year,
        "updatedAt": today_iso,
        "holidays": new_holidays,
    }
    HOLIDAYS_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"INFO: Updated holidays.json to v{new_version} "
        f"({len(new_holidays)} dates, ~{new_last_year})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
