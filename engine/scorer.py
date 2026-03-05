"""
scorer.py
SignalPulse Signal Scoring Algorithm.
This score is the core differentiator — no other trend site quantifies WHY something trends.

Score 1–100 based on:
  - Velocity (how fast it's climbing)  40%
  - Cross-platform presence             30%
  - Recency (how fresh)                 20%
  - Regional relevance multiplier       10%
"""

import os
import sys
from datetime import datetime, timezone, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.utils import load_config, log_info, parse_iso


def score_signal(raw_item, all_items):
    """
    Score a single signal item 1–100.
    all_items = full list (used for cross-platform detection).
    """
    config = load_config()
    weights = config["score_weights"]

    title_lower = raw_item.get("title", "").lower()

    # ── 1. Velocity Score (0–100) ────────────────────────────────────────────
    # Proxy: HN score, Reddit upvotes, Wikipedia views
    source = raw_item.get("source", "")
    velocity = 50  # baseline

    if source == "hackernews":
        hn_score = raw_item.get("score", 0)
        comments = raw_item.get("comments", 0)
        # HN score 50–500+ → velocity 40–95
        velocity = min(95, 40 + int(hn_score / 6) + int(comments / 10))

    elif source == "reddit":
        reddit_score = raw_item.get("score", 0)
        if reddit_score > 0:
            velocity = min(90, 30 + int(reddit_score / 10))
        else:
            velocity = 45  # RSS doesn't always expose scores

    elif source == "wikipedia":
        views = raw_item.get("views", 0)
        rank = raw_item.get("rank", 100)
        velocity = min(95, max(30, 95 - rank))  # rank 1 = score 94

    elif source == "newsapi":
        # No engagement data — use recency as velocity proxy
        velocity = 55

    # ── 2. Cross-Platform Score (0–100) ────────────────────────────────────
    # Count how many other sources mention similar title words
    title_words = set(w for w in title_lower.split() if len(w) > 4)
    cross_count = 0
    for other in all_items:
        if other is raw_item:
            continue
        other_lower = other.get("title", "").lower()
        overlap = sum(1 for w in title_words if w in other_lower)
        if overlap >= 2:
            cross_count += 1

    cross_score = min(100, cross_count * 20)  # each platform hit = +20 points

    # ── 3. Recency Score (0–100) ─────────────────────────────────────────────
    pub_dt = parse_iso(raw_item.get("published_at", ""))
    now = datetime.now(timezone.utc)
    age_hours = (now - pub_dt).total_seconds() / 3600

    if age_hours <= 2:
        recency = 100
    elif age_hours <= 6:
        recency = 90
    elif age_hours <= 12:
        recency = 75
    elif age_hours <= 24:
        recency = 60
    elif age_hours <= 48:
        recency = 40
    else:
        recency = 20

    # ── 4. Regional Relevance Score (0–100) ─────────────────────────────────
    region = raw_item.get("region", "Global")
    regional = 80 if region == "India" else 50  # India content gets boost for our audience

    # ── Final Weighted Score ──────────────────────────────────────────────────
    final = (
        velocity   * weights["velocity"]   +
        cross_score * weights["cross_platform"] +
        recency    * weights["recency"]    +
        regional   * weights["regional"]
    )
    final = max(1, min(100, int(final)))

    return {
        "score": final,
        "score_breakdown": {
            "velocity": int(velocity),
            "cross_platform": int(cross_score),
            "recency": int(recency),
            "regional": int(regional)
        }
    }


def get_score_label(score):
    """Return human-readable label for score ranges."""
    if score >= 80:
        return "🔥 Hot Signal"
    elif score >= 60:
        return "📈 Rising"
    elif score >= 40:
        return "💡 Emerging"
    else:
        return "📡 Watching"


def get_score_color(score):
    """Return CSS color class for score badge."""
    if score >= 80:
        return "score-hot"
    elif score >= 60:
        return "score-rising"
    elif score >= 40:
        return "score-emerging"
    else:
        return "score-watching"
