#!/usr/bin/env python3
"""
Trilingual (English, Hindi, Bengali) Auto-Updater for India Pay Revision Hub (data.json).
Fetches live Google News RSS feeds across EN, HI, and BN for 8th CPC, 4th PRC (CPSEs),
and West Bengal 7th Pay Commission, deduplicates, and updates snapshotDate in IST.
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

# (track, lang, hl, ceid, query)
FEEDS = [
    # English feeds
    ("8th CPC", "en", "en-IN", "IN:en", "8th Pay Commission India"),
    ("8th CPC", "en", "en-IN", "IN:en", "Central government DA hike 2025 2026"),
    ("4th PRC", "en", "en-IN", "IN:en", "4th PRC CPSE PSU pay revision"),
    ("4th PRC", "en", "en-IN", "IN:en", "CPSE IDA rate revision DPE"),
    ("WB 7th PC", "en", "en-IN", "IN:en", "West Bengal 7th Pay Commission"),
    ("WB 7th PC", "en", "en-IN", "IN:en", "West Bengal DA hike ROPA 2019"),
    # Hindi feeds
    ("8th CPC", "hi", "hi", "IN:hi", "8वां वेतन आयोग DA महंगाई भत्ता"),
    ("4th PRC", "hi", "hi", "IN:hi", "PSU CPSE वेतन संशोधन IDA"),
    ("WB 7th PC", "hi", "hi", "IN:hi", "पश्चिम बंगाल 7वां वेतन आयोग DA"),
    # Bengali feeds
    ("WB 7th PC", "bn", "bn", "IN:bn", "পশ্চিমবঙ্গ সপ্তম বেতন কমিশন DA"),
    ("8th CPC", "bn", "bn", "IN:bn", "অষ্টম বেতন কমিশন কেন্দ্রীয় সরকার DA"),
]

OFFICIAL_DOMAINS = (
    "gov.in", "nic.in", "pib.gov.in", "8cpc.gov.in", "dpe.gov.in", "7spc.wb.gov.in", "wbxpress.com"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


def clean_text(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_rss(track: str, lang: str, hl: str, ceid: str, query: str):
    url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(query)
        + f"&hl={hl}&gl=IN&ceid={ceid}"
    )
    req = urllib.request.Request(url, headers=HEADERS)
    items = []
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        raw_items = root.findall(".//item")
        print(f"  [{track} | {lang}] '{query}' -> {len(raw_items)} raw RSS items")
        for el in raw_items:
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
            summary_map = {
                "hi": f"{source} द्वारा {date_str} को प्रकाशित। पूरा समाचार पढ़ने के लिए Read Source पर क्लिक करें।",
                "bn": f"{source}-এ {date_str} তারিখে প্রকাশিত। সম্পূর্ণ খবর পড়তে Read Source-এ ক্লিক করুন।",
                "en": f"Reported by {source} on {date_str}. Click Read Source for the full update.",
            }
            items.append({
                "id": uid,
                "date": date_str,
                "track": track,
                "lang": lang,
                "type": item_type,
                "headline": headline,
                "summary": summary_map.get(lang, summary_map["en"]),
                "source": source,
                "url": link,
            })
    except Exception as exc:
        print(f"  ERROR [{track} | {lang}]: {exc}")
    return items


def main():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    existing = data.get("news", [])
    seen_keys = {
        re.sub(r"\W+", "", (item.get("headline") or "").lower())[:70]
        for item in existing
    }

    added = 0
    for track, lang, hl, ceid, query in FEEDS:
        for item in fetch_rss(track, lang, hl, ceid, query):
            key = re.sub(r"\W+", "", item["headline"].lower())[:70]
            if key and key not in seen_keys:
                seen_keys.add(key)
                existing.append(item)
                added += 1
        time.sleep(0.4)

    existing.sort(key=lambda x: x.get("date", ""), reverse=True)
    data["news"] = existing[:MAX_ITEMS]

    now_ist = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
    data["snapshotDate"] = (
        now_ist.strftime("%b %-d, %Y · %I:%M %p IST")
        if os.name != "nt"
        else now_ist.strftime("%b %d, %Y · %I:%M %p IST")
    )

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Done: added {added} new items. Total archive size: {len(data['news'])}.")


if __name__ == "__main__":
    main()
