"""
fetcher_hackernews.py
Fetches top stories from Hacker News API.
Completely free, no auth, no limits.
"""

import requests
import json
import os
import sys
from datetime import datetime, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import load_config, save_raw, log_info, log_error

HN_TOP = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM = "https://hacker-news.firebaseio.com/v0/item/{id}.json"

def fetch_hackernews():
    config = load_config()
    sources_config = load_config("sources")
    fetch_count = sources_config["hackernews"]["fetch_count"]
    min_score = sources_config["hackernews"]["min_score"]

    results = []

    try:
        response = requests.get(HN_TOP, timeout=10)
        response.raise_for_status()
        story_ids = response.json()[:fetch_count * 2]  # fetch extra to filter by score
    except Exception as e:
        log_error(f"HackerNews top stories fetch failed: {e}")
        return []

    fetched = 0
    for story_id in story_ids:
        if fetched >= fetch_count:
            break
        try:
            item_url = HN_ITEM.format(id=story_id)
            resp = requests.get(item_url, timeout=8)
            resp.raise_for_status()
            item = resp.json()

            if not item or item.get("type") != "story":
                continue
            if item.get("score", 0) < min_score:
                continue
            if not item.get("title"):
                continue

            results.append({
                "source": "hackernews",
                "source_category": "Technology",
                "title": item.get("title", ""),
                "description": item.get("text", "")[:500] if item.get("text") else "",
                "url": item.get("url", f"https://news.ycombinator.com/item?id={story_id}"),
                "score": item.get("score", 0),
                "comments": item.get("descendants", 0),
                "author": item.get("by", ""),
                "published_at": datetime.fromtimestamp(
                    item.get("time", 0), tz=timezone.utc
                ).isoformat() if item.get("time") else "",
                "fetched_at": datetime.now(timezone.utc).isoformat()
            })
            fetched += 1

        except Exception as e:
            log_error(f"HackerNews item {story_id} failed: {e}")
            continue

    save_raw("hackernews", results)
    log_info(f"HackerNews: {len(results)} stories fetched (min score {min_score})")
    return results


if __name__ == "__main__":
    items = fetch_hackernews()
    print(f"Fetched {len(items)} items from HackerNews")
