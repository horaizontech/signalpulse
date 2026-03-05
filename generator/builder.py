"""
builder.py
SignalPulse Static Site Generator.

Reads data/published/signals_published.json
Outputs:
  - site/index.html                          (homepage)
  - site/signals/{slug}/index.html           (one per signal)
  - site/categories/{cat}/index.html         (one per category)
  - site/trending/index.html                 (leaderboard)
  - site/signals_index.json                  (search index)

Run: python generator/builder.py
"""

import json
import os
import sys
import re
import time
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "engine"))

from engine.utils import load_config, load_published, log_info, log_error, slugify

TEMPLATES = ROOT / "generator" / "templates"
SITE = ROOT / "site"

# ── Template Loader ────────────────────────────────────────────────────────────
def load_template(name):
    path = TEMPLATES / name
    if not path.exists():
        raise FileNotFoundError(f"Template not found: {path}")
    return path.read_text(encoding="utf-8")

# ── Write Page ─────────────────────────────────────────────────────────────────
def write_page(rel_path, html):
    path = SITE / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")

# ── Score Color Helper ─────────────────────────────────────────────────────────
def score_css(score):
    if score >= 80: return "var(--hot)"
    if score >= 60: return "var(--rising)"
    if score >= 40: return "var(--emerge)"
    return "var(--watch)"

def score_class(score_color_field):
    # Map stored color class to CSS color var
    mapping = {
        "score-hot":      "var(--hot)",
        "score-rising":   "var(--rising)",
        "score-emerging": "var(--emerge)",
        "score-watching": "var(--watch)"
    }
    return mapping.get(score_color_field, "var(--watch)")

# ── Signal Card HTML ───────────────────────────────────────────────────────────
def render_signal_card(signal):
    color = score_class(signal.get("score_color", "score-watching"))
    score = signal.get("score", 0)
    title = signal.get("title", "")
    slug  = signal.get("signal_id", "")
    category = signal.get("category", "")
    region   = signal.get("region", "Global")
    summary  = signal.get("summary", "")
    label    = signal.get("score_label", "")
    source   = signal.get("source_name", "")
    pub_at   = signal.get("published_at", "")
    score_color_class = signal.get("score_color", "score-watching")

    return f"""<div class="signal-card" data-category="{category}" data-slug="{slug}">
  <div class="score-badge {score_color_class}">
    <span class="score-num">{score}</span>
    <span class="score-unit">SIG</span>
  </div>
  <div class="signal-body">
    <div class="signal-meta">
      <span class="signal-category">{category}</span>
      <span class="signal-region mono">{region}</span>
    </div>
    <div class="signal-title">{title}</div>
    <div class="signal-summary">{summary}</div>
  </div>
  <div class="signal-right">
    <span class="signal-label" style="color:{color}">{label}</span>
    <span class="signal-time" data-timestamp="{pub_at}">recently</span>
    <span class="signal-source mono">{source}</span>
  </div>
</div>"""

# ── Leaderboard Item HTML ──────────────────────────────────────────────────────
def render_leaderboard_item(signal, rank):
    color = score_class(signal.get("score_color", "score-watching"))
    return f"""<a href="/signals/{signal['signal_id']}/" class="leaderboard-item" style="display:flex; align-items:center; gap:12px; padding:10px 16px; border-bottom:1px solid var(--border); transition:background 0.12s; cursor:pointer; text-decoration:none;">
  <span class="lb-rank">{rank}</span>
  <span class="lb-score" style="color:{color}">{signal['score']}</span>
  <span class="lb-title">{signal['title']}</span>
</a>"""

# ── Category Link HTML ─────────────────────────────────────────────────────────
def render_category_links(categories, counts, current=None):
    html = ""
    for cat, count in sorted(counts.items(), key=lambda x: -x[1]):
        cat_slug = cat.lower()
        active = ' style="color:var(--accent)"' if cat == current else ""
        html += f"""<a href="/categories/{cat_slug}/" style="display:flex; justify-content:space-between; align-items:center; padding:10px 16px; border-bottom:1px solid var(--border); transition:background 0.12s; text-decoration:none;"{active}>
  <span style="font-size:13px; color:var(--text-primary)">{cat}</span>
  <span class="mono muted" style="font-size:11px">{count}</span>
</a>"""
    return html

# ── Related Signals Section ────────────────────────────────────────────────────
def render_related_section(related_slugs, all_signals_map):
    related = [all_signals_map[s] for s in related_slugs if s in all_signals_map]
    if not related:
        return ""
    cards = ""
    for s in related[:3]:
        color = score_class(s.get("score_color", "score-watching"))
        cards += f"""<a href="/signals/{s['signal_id']}/" class="related-card" style="text-decoration:none">
  <div class="related-score" style="color:{color}">{s['score']} — {s.get('score_label','')}</div>
  <div class="related-title">{s['title']}</div>
</a>"""
    return f"""<div class="signal-content-block">
  <h2>Related Signals</h2>
  <div class="related-grid">{cards}</div>
</div>"""

# ── Tags HTML ──────────────────────────────────────────────────────────────────
def render_tags(tags):
    return "".join(f'<span class="tag">{t}</span>' for t in tags)

# ── Trending Row HTML ──────────────────────────────────────────────────────────
def render_trending_row(signal, rank):
    color = score_class(signal.get("score_color", "score-watching"))
    return f"""<a href="/signals/{signal['signal_id']}/" class="trending-row" style="text-decoration:none;">
  <span class="tr-rank">{rank}</span>
  <div class="tr-score">
    <span class="score-badge {signal.get('score_color','score-watching')}" style="width:40px;height:40px;font-size:14px;">
      <span class="score-num" style="font-size:14px;">{signal['score']}</span>
    </span>
  </div>
  <div class="tr-title">{signal['title']}</div>
  <span class="tr-source">{signal.get('source_name','')}</span>
  <span class="tr-time" data-timestamp="{signal.get('published_at','')}">recently</span>
</a>"""

# ── Main Builder ───────────────────────────────────────────────────────────────
def build_site():
    start = time.time()
    config = load_config()
    site_url = config.get("site_url", "https://signalpulse.com").rstrip("/")
    ai_name  = config.get("ai_product_name", "YOUR PRODUCT")
    ai_url   = config.get("ai_product_url", "#")
    ai_tag   = config.get("ai_product_tagline", "Coming soon")

    signals = load_published()
    if not signals:
        log_error("Builder: No published signals found. Run pipeline.py first.")
        print("ERROR: No signals found. Run: python engine/pipeline.py")
        return False

    log_info(f"Builder: Building site with {len(signals)} signals...")

    # Build lookup map + category counts
    signals_map = {s["signal_id"]: s for s in signals}
    cat_counts = {}
    for s in signals:
        cat = s.get("category", "Technology")
        cat_counts[cat] = cat_counts.get(cat, 0) + 1

    now_iso = datetime.now(timezone.utc).isoformat()
    hot_count = sum(1 for s in signals if s.get("score", 0) >= 80)
    india_count = sum(1 for s in signals if s.get("region") == "India")

    # Common replacements
    common = {
        "{{SITE_URL}}": site_url,
        "{{AI_PRODUCT_NAME}}": ai_name,
        "{{AI_PRODUCT_URL}}": ai_url,
        "{{AI_PRODUCT_TAGLINE}}": ai_tag,
        "{{UPDATED_ISO}}": now_iso,
    }

    def apply(template, replacements):
        for k, v in {**common, **replacements}.items():
            template = template.replace(k, str(v))
        return template

    pages_built = 0

    # ── 1. Homepage ─────────────────────────────────────────────────────────
    tpl = load_template("homepage.html")
    signal_cards_html = "".join(render_signal_card(s) for s in signals)
    leaderboard_html  = "".join(render_leaderboard_item(s, i+1) for i, s in enumerate(signals[:10]))
    category_links_html = render_category_links(list(cat_counts.keys()), cat_counts)

    homepage_html = apply(tpl, {
        "{{SIGNAL_COUNT}}": len(signals),
        "{{HOT_COUNT}}": hot_count,
        "{{INDIA_COUNT}}": india_count,
        "{{LAST_UPDATED}}": datetime.now(timezone.utc).strftime("%H:%M UTC"),
        "{{SIGNAL_CARDS}}": signal_cards_html,
        "{{LEADERBOARD_ITEMS}}": leaderboard_html,
        "{{CATEGORY_LINKS}}": category_links_html,
    })
    write_page("index.html", homepage_html)
    pages_built += 1
    log_info("  ✓ Homepage built")

    # ── 2. Individual Signal Pages ──────────────────────────────────────────
    tpl = load_template("signal_page.html")
    for signal in signals:
        slug = signal["signal_id"]
        bd   = signal.get("score_breakdown", {})
        sources = signal.get("sources", [])
        source_url = sources[0] if sources else "#"
        pub_at = signal.get("published_at", "")

        try:
            pub_dt = datetime.fromisoformat(pub_at.replace("Z","+00:00"))
            pub_display = pub_dt.strftime("%B %d, %Y")
        except Exception:
            pub_display = "Recently"

        html = apply(tpl, {
            "{{SEO_TITLE}}": signal.get("seo_title", f"{signal['title']} — SignalPulse"),
            "{{SEO_DESCRIPTION}}": signal.get("seo_description", ""),
            "{{SEO_KEYWORDS}}": ", ".join(signal.get("seo_keywords", [])),
            "{{SIGNAL_ID}}": slug,
            "{{TITLE}}": signal.get("title", ""),
            "{{TITLE_SHORT}}": signal.get("title", "")[:40] + ("..." if len(signal.get("title","")) > 40 else ""),
            "{{CATEGORY}}": signal.get("category", ""),
            "{{CATEGORY_SLUG}}": signal.get("category", "").lower(),
            "{{REGION}}": signal.get("region", "Global"),
            "{{SCORE}}": signal.get("score", 0),
            "{{SCORE_LABEL}}": signal.get("score_label", ""),
            "{{SCORE_COLOR}}": signal.get("score_color", "score-watching"),
            "{{BD_VELOCITY}}": bd.get("velocity", 0),
            "{{BD_CROSS}}": bd.get("cross_platform", 0),
            "{{BD_RECENCY}}": bd.get("recency", 0),
            "{{BD_REGIONAL}}": bd.get("regional", 0),
            "{{SUMMARY}}": signal.get("summary", ""),
            "{{WHY_IT_MATTERS}}": signal.get("why_it_matters", ""),
            "{{TAGS}}": render_tags(signal.get("tags", [])),
            "{{SOURCE_NAME}}": signal.get("source_name", ""),
            "{{SOURCE_URL}}": source_url,
            "{{PUBLISHED_AT}}": pub_at,
            "{{UPDATED_AT}}": signal.get("updated_at", pub_at),
            "{{PUBLISHED_DISPLAY}}": pub_display,
            "{{OG_IMAGE}}": f"{site_url}/assets/images/og/{slug}-og.jpg",
            "{{RELATED_SECTION}}": render_related_section(signal.get("related_signals",[]), signals_map),
        })
        write_page(f"signals/{slug}/index.html", html)
        pages_built += 1

    log_info(f"  ✓ {len(signals)} signal pages built")

    # ── 3. Category Pages ───────────────────────────────────────────────────
    tpl = load_template("category_page.html")
    for cat, count in cat_counts.items():
        cat_signals = [s for s in signals if s.get("category") == cat]
        cat_slug = cat.lower()
        cards_html = "".join(render_signal_card(s) for s in cat_signals)
        all_cat_links = render_category_links(list(cat_counts.keys()), cat_counts, current=cat)

        html = apply(tpl, {
            "{{CATEGORY}}": cat,
            "{{CATEGORY_SLUG}}": cat_slug,
            "{{SIGNAL_COUNT}}": count,
            "{{SIGNAL_CARDS}}": cards_html,
            "{{ALL_CATEGORY_LINKS}}": all_cat_links,
        })
        write_page(f"categories/{cat_slug}/index.html", html)
        pages_built += 1

    log_info(f"  ✓ {len(cat_counts)} category pages built")

    # ── 4. Trending Page ────────────────────────────────────────────────────
    tpl = load_template("trending_page.html")
    trending_rows = "".join(render_trending_row(s, i+1) for i, s in enumerate(signals))
    html = apply(tpl, {
        "{{SIGNAL_COUNT}}": len(signals),
        "{{TRENDING_ROWS}}": trending_rows,
    })
    write_page("trending/index.html", html)
    pages_built += 1
    log_info("  ✓ Trending page built")

    # ── 5. Search Index JSON ────────────────────────────────────────────────
    search_index = [
        {
            "id":       s["signal_id"],
            "title":    s["title"],
            "category": s.get("category", ""),
            "score":    s.get("score", 0),
            "color":    s.get("score_color", "score-watching"),
            "region":   s.get("region", "Global"),
        }
        for s in signals
    ]
    (SITE / "signals_index.json").write_text(
        json.dumps(search_index, ensure_ascii=False),
        encoding="utf-8"
    )
    log_info("  ✓ Search index built")

    elapsed = round(time.time() - start, 2)
    log_info(f"Builder complete: {pages_built} pages in {elapsed}s")
    print(f"\n✓ Site built: {pages_built} pages in {elapsed}s")
    print(f"  Signals: {len(signals)}")
    print(f"  Categories: {len(cat_counts)}")
    print(f"  Hot signals: {hot_count}")
    print(f"  India signals: {india_count}")
    return True


if __name__ == "__main__":
    success = build_site()
    sys.exit(0 if success else 1)
