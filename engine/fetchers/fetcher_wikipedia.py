"""
fetcher_wikipedia.py
Fetches trending Wikipedia articles by pageviews.
Completely free, no auth, no limits.
"""

import requests
import os
import sys
from datetime import datetime, timezone, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import load_config, save_raw, log_info, log_error

WIKI_ENDPOINT = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{year}/{month}/{day}"

SKIP_TITLES = {
    "Main_Page", "Special:Search", "Wikipedia:Featured_pictures",
    "Special:Random", "Wikipedia:Contents"
}

def fetch_wikipedia():
    sources_config = load_config("sources")
    fetch_count = sources_config["wikipedia_trending"]["fetch_count"]

    results = []

    # Use yesterday's data (today's not always available yet)
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    url = WIKI_ENDPOINT.format(
        year=yesterday.strftime("%Y"),
        month=yesterday.strftime("%m"),
        day=yesterday.strftime("%d")
    )

    try:
        response = requests.get(url, timeout=10, headers={"User-Agent": "SignalPulse/1.0"})
        response.raise_for_status()
        data = response.json()

        articles = data.get("items", [{}])[0].get("articles", [])

        for article in articles[:fetch_count * 2]:
            title = article.get("article", "")
            if title in SKIP_TITLES or title.startswith("Special:"):
                continue

            clean_title = title.replace("_", " ")
            results.append({
                "source": "wikipedia",
                "source_category": "General",
                "title": clean_title,
                "description": f"Trending on Wikipedia with {article.get('views', 0):,} views",
                "url": f"https://en.wikipedia.org/wiki/{title}",
                "views": article.get("views", 0),
                "rank": article.get("rank", 0),
                "published_at": yesterday.isoformat(),
                "fetched_at": datetime.now(timezone.utc).isoformat()
            })

            if len(results) >= fetch_count:
                break

        log_info(f"Wikipedia: {len(results)} trending articles fetched for {yesterday.strftime('%Y-%m-%d')}")

    except Exception as e:
        log_error(f"Wikipedia trending fetch failed: {e}")

    save_raw("wikipedia", results)
    return results


if __name__ == "__main__":
    items = fetch_wikipedia()
    print(f"Fetched {len(items)} items from Wikipedia Trending")
