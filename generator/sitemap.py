"""
sitemap.py
Auto-generates XML sitemap after every build.
Submitted to Google Search Console and Bing Webmaster Tools.
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from engine.utils import load_config, load_published, log_info

def build_sitemap():
    config = load_config()
    site_url = config.get("site_url", "https://signalpulse.com").rstrip("/")
    signals = load_published()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    urls = []

    # Homepage
    urls.append({"loc": f"{site_url}/", "changefreq": "hourly", "priority": "1.0", "lastmod": today})
    urls.append({"loc": f"{site_url}/trending/", "changefreq": "hourly", "priority": "0.9", "lastmod": today})

    # Category pages
    categories = set(s.get("category", "Technology") for s in signals)
    for cat in categories:
        urls.append({
            "loc": f"{site_url}/categories/{cat.lower()}/",
            "changefreq": "daily",
            "priority": "0.8",
            "lastmod": today
        })

    # Signal pages
    for signal in signals:
        pub = signal.get("published_at", today)[:10]
        urls.append({
            "loc": f"{site_url}/signals/{signal['signal_id']}/",
            "changefreq": "weekly",
            "priority": "0.7",
            "lastmod": pub
        })

    # Build XML
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    ]

    for u in urls:
        xml_lines.append("  <url>")
        xml_lines.append(f"    <loc>{u['loc']}</loc>")
        xml_lines.append(f"    <lastmod>{u['lastmod']}</lastmod>")
        xml_lines.append(f"    <changefreq>{u['changefreq']}</changefreq>")
        xml_lines.append(f"    <priority>{u['priority']}</priority>")
        xml_lines.append("  </url>")

    xml_lines.append("</urlset>")
    xml = "\n".join(xml_lines)

    sitemap_path = ROOT / "site" / "sitemap.xml"
    sitemap_path.write_text(xml, encoding="utf-8")
    log_info(f"Sitemap: {len(urls)} URLs written to sitemap.xml")
    print(f"✓ Sitemap built: {len(urls)} URLs")
    return True


if __name__ == "__main__":
    build_sitemap()
