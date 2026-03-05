"""
processor.py
Takes raw fetched data → deduplicates → enriches → outputs canonical signal JSON.
This is the brain of the pipeline.
"""

import os
import sys
import re
from datetime import datetime, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.utils import (
    load_config, slugify, detect_category, detect_region,
    save_processed, log_info, log_error, now_iso, parse_iso
)
from engine.scorer import score_signal, get_score_label, get_score_color


def build_summary(title, description, source_name=""):
    """Build a clean 2–3 sentence summary from raw data."""
    desc = description or ""
    desc = re.sub(r"<[^>]+>", "", desc)  # strip HTML
    desc = desc.strip()

    if len(desc) > 300:
        # Truncate at sentence boundary
        sentences = desc.split(". ")
        summary = ""
        for s in sentences:
            if len(summary) + len(s) < 280:
                summary += s + ". "
            else:
                break
        desc = summary.strip()

    if not desc:
        desc = f"This signal is gaining traction across {source_name or 'multiple platforms'}."

    return desc


def build_why_it_matters(title, category, region, score):
    """Generate a contextual 'why it matters' paragraph."""
    region_context = "in India and across global markets" if region == "India" else "across global markets"
    score_context = (
        "rapidly gaining momentum" if score >= 70
        else "steadily building presence" if score >= 50
        else "beginning to emerge"
    )
    return (
        f"This {category.lower()} signal is {score_context} {region_context}. "
        f"With a SignalPulse score of {score}, it represents a meaningful shift in how people "
        f"are searching for and engaging with content in this space. "
        f"Marketers, founders, and researchers tracking early signals in {category} "
        f"should note its current velocity."
    )


def deduplicate(raw_items):
    """Remove near-duplicate signals based on title similarity."""
    seen_words = []
    unique = []

    for item in raw_items:
        title = item.get("title", "").lower()
        title_words = set(w for w in title.split() if len(w) > 4)

        is_duplicate = False
        for seen in seen_words:
            overlap = len(title_words & seen)
            if overlap >= 3:
                is_duplicate = True
                break

        if not is_duplicate:
            seen_words.append(title_words)
            unique.append(item)

    log_info(f"Deduplication: {len(raw_items)} → {len(unique)} signals")
    return unique


def process_signals(raw_items):
    """Main processor. Returns list of canonical signal JSONs."""
    config = load_config()
    signals_per_run = config.get("signals_per_run", 30)

    # Sort by a rough quality metric before dedup
    raw_items = sorted(
        raw_items,
        key=lambda x: x.get("score", 0) + (50 if x.get("source") == "hackernews" else 0),
        reverse=True
    )

    unique_items = deduplicate(raw_items)

    signals = []
    for item in unique_items[:signals_per_run * 2]:  # process extras, pick best
        try:
            title = item.get("title", "").strip()
            if not title or len(title) < 10:
                continue

            # Skip clearly non-signal content
            skip_patterns = ["[removed]", "[deleted]", "advertisement", "sponsored"]
            if any(p in title.lower() for p in skip_patterns):
                continue

            description = item.get("description", "") or ""
            source_name = item.get("source_name", item.get("source", ""))
            category = detect_category(title, description)
            region = detect_region(title, description)

            # Score this signal against all items (cross-platform detection)
            score_data = score_signal(item, raw_items)
            score = score_data["score"]

            # Build slug
            slug = slugify(title)
            if not slug:
                continue

            signal = {
                "signal_id": slug,
                "title": title,
                "category": category,
                "region": region,
                "score": score,
                "score_breakdown": score_data["score_breakdown"],
                "score_label": get_score_label(score),
                "score_color": get_score_color(score),
                "summary": build_summary(title, description, source_name),
                "why_it_matters": build_why_it_matters(title, category, region, score),
                "sources": [item.get("url", "")],
                "source_name": source_name,
                "source_type": item.get("source", ""),
                "image_url": item.get("image_url", ""),
                "image_fallback": f"/assets/images/categories/{category.lower()}.jpg",
                "related_signals": [],  # populated in second pass
                "tags": _extract_tags(title, category, region),
                "published_at": now_iso(),
                "updated_at": now_iso(),
                "original_published_at": item.get("published_at", ""),
                "seo_title": f"{title} — SignalPulse",
                "seo_description": build_summary(title, description, source_name)[:155],
                "seo_keywords": _extract_tags(title, category, region),
                "status": "published"
            }
            signals.append(signal)

        except Exception as e:
            log_error(f"Processor failed on item '{item.get('title', 'UNKNOWN')}': {e}")
            continue

    # Second pass: populate related signals
    signals = _add_related_signals(signals)

    # Sort by score descending, take top N
    signals = sorted(signals, key=lambda x: x["score"], reverse=True)
    signals = signals[:signals_per_run]

    save_processed(signals)
    log_info(f"Processor: {len(signals)} signals ready for publishing")
    return signals


def _extract_tags(title, category, region):
    """Extract meaningful tags from title + category."""
    tags = [category]
    if region != "Global":
        tags.append(region)
    # Simple keyword extraction
    stop_words = {"the", "a", "an", "in", "on", "at", "to", "for", "of", "and", "or", "is", "are", "was"}
    words = [w.capitalize() for w in title.split() if len(w) > 4 and w.lower() not in stop_words]
    tags.extend(words[:3])
    return list(dict.fromkeys(tags))  # deduplicate while preserving order


def _add_related_signals(signals):
    """Link each signal to 3 related signals by category and tag overlap."""
    for i, signal in enumerate(signals):
        related = []
        for j, other in enumerate(signals):
            if i == j:
                continue
            # Match by same category or shared tags
            if (signal["category"] == other["category"] or
                    len(set(signal["tags"]) & set(other["tags"])) >= 2):
                related.append(other["signal_id"])
            if len(related) >= 3:
                break
        signal["related_signals"] = related
    return signals
