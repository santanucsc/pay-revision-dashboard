#!/usr/bin/env python3
"""
Auto-Updater & Historical Backfill for Public Sector Pay Revision Dashboard (data.json).
- If data.json has < 150 news items, automatically backfills month-by-month from Jan 16, 2025
  (8th CPC announcement date) to today across 8th CPC, 4th PRC, and West Bengal 7th Pay Commission.
- On subsequent daily runs, fetches only the latest RSS headlines in ~3 seconds.
Uses only Python 3 standard library (zero pip installs required).
"""
import datetime
import email.utils
import hashlib
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

DATA_FILE = "data.json"
MAX_ITEMS = 600
START_DATE = datetime.date(2025, 1, 16)

FEEDS = [
    ("8th CPC", '"8th Pay Commission" OR "8th CPC" India'),
    ("4th PRC", '"4th PRC" CPSE OR "CPSE IDA" OR "PSU pay revision 2027" India'),
    ("WB 7th PC", '"7th Pay Commission" "West Bengal" OR "West Bengal DA"'),
]

OFFICIAL_DOMAINS = (
    "gov.in", "nic.in", "pib.gov.in", "8cpc.gov.in", "dpe.gov.in", "7spc.wb.gov.in", "wbxpress.com"
)


def clean_text(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def month_windows(start_dt: datetime.date, end_dt: datetime.date):
    """Yield (window_start_iso, window_end_iso) pairs in ~30-day chunks from start_dt to end_dt."""
    cur = start_dt
    while cur <= end_dt:
        nxt = cur + datetime.timedelta(days=30)
        yield cur.isoformat(), min(nxt, end_dt + datetime.timedelta(days=1)).isoformat()
        cur = nxt


def fetch_rss(track: str, query: str):
    url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(query)
        + "&hl=en-IN&gl=IN&ceid=IN:en"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PayDashboardBot/1.0"})
    items = []
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        for el in root.findall(".//item"):
            raw_title = clean_text(el.findtext("title", ""))
            link = (el.findtext("link") or "").strip()
            pub_raw = (el.findtext("pubDate") or "").strip()
            source_el = el.find("source")
            source = clean_text(source_el.text) if source_el is not None and source_el.text else "News"

            if " - " in raw_title and source != "News":
                headline = raw_title.rsplit(" - ", 1)[0].strip()
            else:
                headline = raw_title

            try:
                dt = email.utils.parsedate_to_datetime(pub_raw)
                date_str = dt.strftime("%Y-%m-%d")
            except Exception:
                date_str = datetime.date.today().isoformat()

            if date_str < "2025-01-16" or not headline or not link:
                continue

            item_type = "Official Order" if any(d in link.lower() for d in OFFICIAL_DOMAINS) else "News"
            uid = "rss-" + hashlib.sha1((headline.lower() + date_str).encode("utf-8")).hexdigest()[:10]

            items.append({
                "id": uid,
                "date": date_str,
                "track": track,
                "type": item_type,
                "headline": headline,
                "summary": f"Reported by {source} on {date_str}. Click Read Source for the full update.",
                "source": source,
                "url": link,
            })
    except Exception as exc:
        print(f"Warning: could not fetch feed for {track}: {exc}")
    return items


def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    existing = data.get("news", [])
    seen_keys = {
        re.sub(r"[^a-z0-9]+", "", (item.get("headline") or "").lower())[:70]
        for item in existing
    }

    added = 0
    today = datetime.date.today()

    if len(existing) < 150:
        print("Running one-time historical backfill from 2025-01-16 to today...")
        for win_start, win_end in month_windows(START_DATE, today):
            for track, base_query in FEEDS:
                dated_query = f"({base_query}) after:{win_start} before:{win_end}"
                for item in fetch_rss(track, dated_query):
                    key = re.sub(r"[^a-z0-9]+", "", item["headline"].lower())[:70]
                    if key and key not in seen_keys:
                        seen_keys.add(key)
                        existing.append(item)
                        added += 1
                time.sleep(0.35)
    else:
        print("Running daily incremental update...")
        for track, query in FEEDS:
            for item in fetch_rss(track, query):
                key = re.sub(r"[^a-z0-9]+", "", item["headline"].lower())[:70]
                if key and key not in seen_keys:
                    seen_keys.add(key)
                    existing.append(item)
                    added += 1

    existing.sort(key=lambda x: x.get("date", ""), reverse=True)
    data["news"] = existing[:MAX_ITEMS]

    now_ist = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
    data["snapshotDate"] = now_ist.strftime("%b %-d, %Y") if os.name != "nt" else now_ist.strftime("%b %d, %Y")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Done: added {added} new items. Total archive size: {len(data['news'])}.")


if __name__ == "__main__":
    main()
