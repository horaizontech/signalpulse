"""
fetcher_reddit.py
Fetches trending posts from Reddit via public RSS feeds.
Zero API key needed. Works on free tier forever.
"""

import feedparser
import os
import sys
from datetime import datetime, timezone
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import load_config, save_raw, log_info, log_error

REDDIT_RSS = "https://www.reddit.com/r/{subreddit}/.rss"

HEADERS = {
    "User-Agent": "SignalPulse/1.0 (signal intelligence crawler)"
}

def fetch_reddit():
    sources_config = load_config("sources")
    subreddits = sources_config["reddit_rss"]["subreddits"]
    posts_per_sub = sources_config["reddit_rss"]["posts_per_subreddit"]

    results = []

    for subreddit in subreddits:
        try:
            url = REDDIT_RSS.format(subreddit=subreddit)
            feed = feedparser.parse(url, request_headers=HEADERS)

            if feed.bozo and not feed.entries:
                log_error(f"Reddit RSS parse failed for r/{subreddit}: {feed.bozo_exception}")
                continue

            count = 0
            for entry in feed.entries[:posts_per_sub]:
                title = entry.get("title", "").strip()
                if not title or title.lower() == "removed":
                    continue

                # Extract upvote score from tags if available
                score = 0
                for tag in entry.get("tags", []):
                    if tag.get("term", "").isdigit():
                        score = int(tag["term"])
                        break

                results.append({
                    "source": "reddit",
                    "source_category": subreddit,
                    "title": title,
                    "description": entry.get("summary", "")[:500],
                    "url": entry.get("link", ""),
                    "author": entry.get("author", ""),
                    "published_at": entry.get("published", ""),
                    "score": score,
                    "fetched_at": datetime.now(timezone.utc).isoformat()
                })
                count += 1

            log_info(f"Reddit: r/{subreddit} → {count} posts")
            time.sleep(1)  # be polite to Reddit's servers

        except Exception as e:
            log_error(f"Reddit RSS r/{subreddit} failed: {e}")
            continue

    save_raw("reddit", results)
    log_info(f"Reddit: total {len(results)} posts fetched from {len(subreddits)} subreddits")
    return results


if __name__ == "__main__":
    items = fetch_reddit()
    print(f"Fetched {len(items)} items from Reddit RSS")
