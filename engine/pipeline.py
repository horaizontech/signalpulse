"""
pipeline.py
Master orchestrator for the SignalPulse data pipeline.
Run this file once daily (via Task Scheduler or GitHub Actions).

Pipeline order:
  1. Fetch  → 2. Merge  → 3. Process/Score  → 4. Save  → 5. Log
"""

import os
import sys
import json
import time
from datetime import datetime, timezone
from pathlib import Path

# Ensure engine is importable
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from engine.utils import log_info, log_error, load_config, save_published, now_iso

def run_pipeline():
    start = time.time()
    log_info("=" * 60)
    log_info(f"PIPELINE START — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    log_info("=" * 60)

    all_raw = []

    # ── Step 1: Fetch from all sources ───────────────────────────────────────
    log_info("Step 1: Fetching from all sources...")

    # Hacker News (always runs — no limits)
    try:
        from engine.fetchers.fetcher_hackernews import fetch_hackernews
        hn_items = fetch_hackernews()
        all_raw.extend(hn_items)
        log_info(f"  ✓ HackerNews: {len(hn_items)} items")
    except Exception as e:
        log_error(f"  ✗ HackerNews failed: {e}")

    # Reddit RSS (always runs — no limits)
    try:
        from engine.fetchers.fetcher_reddit import fetch_reddit
        reddit_items = fetch_reddit()
        all_raw.extend(reddit_items)
        log_info(f"  ✓ Reddit RSS: {len(reddit_items)} items")
    except Exception as e:
        log_error(f"  ✗ Reddit RSS failed: {e}")

    # NewsAPI (runs but respects daily limit)
    try:
        from engine.fetchers.fetcher_newsapi import fetch_newsapi
        news_items = fetch_newsapi()
        all_raw.extend(news_items)
        log_info(f"  ✓ NewsAPI: {len(news_items)} items")
    except Exception as e:
        log_error(f"  ✗ NewsAPI failed: {e}")

    # Wikipedia Trending (always runs — no limits)
    try:
        from engine.fetchers.fetcher_wikipedia import fetch_wikipedia
        wiki_items = fetch_wikipedia()
        all_raw.extend(wiki_items)
        log_info(f"  ✓ Wikipedia: {len(wiki_items)} items")
    except Exception as e:
        log_error(f"  ✗ Wikipedia failed: {e}")

    log_info(f"Step 1 complete: {len(all_raw)} total raw items collected")

    if not all_raw:
        log_error("PIPELINE ABORTED: No data fetched from any source")
        return False

    # ── Step 2: Process, deduplicate, score ──────────────────────────────────
    log_info("Step 2: Processing and scoring signals...")
    try:
        from engine.processors.processor import process_signals
        signals = process_signals(all_raw)
        log_info(f"Step 2 complete: {len(signals)} signals scored and processed")
    except Exception as e:
        log_error(f"Step 2 FAILED: {e}")
        return False

    if not signals:
        log_error("PIPELINE ABORTED: Processor returned zero signals")
        return False

    # ── Step 3: Save published JSON ───────────────────────────────────────────
    log_info("Step 3: Saving published data...")
    try:
        # Save today's signals
        save_published(signals)

        # Also save to archive with date key
        date_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        archive_path = ROOT / "data" / "archive" / f"signals_{date_key}.json"
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        with open(archive_path, "w", encoding="utf-8") as f:
            json.dump(signals, f, ensure_ascii=False, indent=2)
        log_info(f"  ✓ Archived to {archive_path.name}")

        log_info(f"Step 3 complete: {len(signals)} signals saved")
    except Exception as e:
        log_error(f"Step 3 FAILED: {e}")
        return False

    elapsed = round(time.time() - start, 2)
    log_info("=" * 60)
    log_info(f"PIPELINE COMPLETE in {elapsed}s — {len(signals)} signals ready")
    log_info("Next: Run generator/builder.py to generate HTML pages")
    log_info("=" * 60)
    return True


if __name__ == "__main__":
    success = run_pipeline()
    sys.exit(0 if success else 1)
