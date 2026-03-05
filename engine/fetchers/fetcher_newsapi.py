"""
fetcher_newsapi.py
Fetches trending signals from NewsAPI.org
Free tier: 100 requests/day — we batch carefully.
"""

import requests
import json
import os
import sys
from datetime import datetime, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import load_config, save_raw, log_info, log_error, slugify

def fetch_newsapi():
    config = load_config()
    sources_config = load_config("sources")
    api_key = sources_config["newsapi"]["key"]
    queries = sources_config["newsapi"]["queries"]
    categories = sources_config["newsapi"]["categories"]
    
    results = []
    request_count = 0

    # Fetch by category (uses 1 request each = 3 requests)
    for category in categories:
        if request_count >= 90:  # stay under daily limit
            break
        try:
            url = sources_config["newsapi"]["endpoint"]
            params = {
                "apiKey": api_key,
                "category": category,
                "language": "en",
                "pageSize": 20
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            request_count += 1

            for article in data.get("articles", []):
                if not article.get("title") or article["title"] == "[Removed]":
                    continue
                results.append({
                    "source": "newsapi",
                    "source_category": category,
                    "title": article.get("title", ""),
                    "description": article.get("description", ""),
                    "url": article.get("url", ""),
                    "published_at": article.get("publishedAt", ""),
                    "source_name": article.get("source", {}).get("name", ""),
                    "image_url": article.get("urlToImage", ""),
                    "fetched_at": datetime.now(timezone.utc).isoformat()
                })
            log_info(f"NewsAPI: fetched {len(data.get('articles', []))} articles for category '{category}'")

        except Exception as e:
            log_error(f"NewsAPI category '{category}' failed: {e}")

    # Fetch by keyword query (1 request each, use max 5)
    for query in queries[:5]:
        if request_count >= 90:
            break
        try:
            url = sources_config["newsapi"]["sources_endpoint"]
            params = {
                "apiKey": api_key,
                "q": query,
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": 10
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            request_count += 1

            for article in data.get("articles", []):
                if not article.get("title") or article["title"] == "[Removed]":
                    continue
                results.append({
                    "source": "newsapi",
                    "source_category": "query:" + query,
                    "title": article.get("title", ""),
                    "description": article.get("description", ""),
                    "url": article.get("url", ""),
                    "published_at": article.get("publishedAt", ""),
                    "source_name": article.get("source", {}).get("name", ""),
                    "image_url": article.get("urlToImage", ""),
                    "fetched_at": datetime.now(timezone.utc).isoformat()
                })
            log_info(f"NewsAPI: fetched {len(data.get('articles', []))} articles for query '{query}'")

        except Exception as e:
            log_error(f"NewsAPI query '{query}' failed: {e}")

    save_raw("newsapi", results)
    log_info(f"NewsAPI: total {len(results)} items fetched, {request_count} requests used")
    return results


if __name__ == "__main__":
    items = fetch_newsapi()
    print(f"Fetched {len(items)} items from NewsAPI")
