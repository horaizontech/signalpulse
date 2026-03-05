"""
utils.py
Shared utilities for the SignalPulse engine.
All fetchers, processors, and generators import from here.
"""

import json
import os
import re
import logging
from datetime import datetime, timezone
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_PUBLISHED = ROOT / "data" / "published"
DATA_ARCHIVE = ROOT / "data" / "archive"
CONFIG_DIR = ROOT / "config"
LOGS_DIR = ROOT / "logs"

# ── Logging Setup ──────────────────────────────────────────────────────────────
def _setup_logger(name, log_file):
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        fh = logging.FileHandler(LOGS_DIR / log_file, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(fh)
        logger.addHandler(ch)
    return logger

_pipeline_log = _setup_logger("pipeline", "pipeline.log")
_error_log = _setup_logger("errors", "errors.log")

def log_info(msg):
    _pipeline_log.info(msg)

def log_error(msg):
    _error_log.error(msg)
    _pipeline_log.error(msg)

# ── Config Loaders ─────────────────────────────────────────────────────────────
def load_config(name="settings"):
    path = CONFIG_DIR / f"{name}.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ── Raw Data I/O ───────────────────────────────────────────────────────────────
def save_raw(source_name, data):
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = DATA_RAW / f"{source_name}_{timestamp}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    log_info(f"Saved raw data: {path.name} ({len(data)} items)")
    return path

def load_latest_raw(source_name):
    """Load the most recent raw file for a given source."""
    files = sorted(DATA_RAW.glob(f"{source_name}_*.json"), reverse=True)
    if not files:
        return []
    with open(files[0], "r", encoding="utf-8") as f:
        return json.load(f)

def save_processed(data, filename="signals_processed.json"):
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    path = DATA_PROCESSED / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    log_info(f"Saved processed: {filename} ({len(data)} signals)")
    return path

def load_processed(filename="signals_processed.json"):
    path = DATA_PROCESSED / filename
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_published(data, filename="signals_published.json"):
    DATA_PUBLISHED.mkdir(parents=True, exist_ok=True)
    path = DATA_PUBLISHED / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    log_info(f"Saved published: {filename} ({len(data)} signals)")
    return path

def load_published():
    path = DATA_PUBLISHED / "signals_published.json"
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# ── Slug Generator ─────────────────────────────────────────────────────────────
def slugify(text, max_length=80):
    """Convert text to a clean URL slug."""
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = text.strip("-")
    return text[:max_length].rstrip("-")

# ── Category Detector ──────────────────────────────────────────────────────────
CATEGORY_KEYWORDS = {
    "AI": ["ai", "artificial intelligence", "machine learning", "llm", "gpt", "openai",
           "claude", "gemini", "chatgpt", "neural", "deep learning", "nlp"],
    "Technology": ["software", "hardware", "tech", "app", "developer", "coding", "python",
                   "javascript", "github", "startup", "saas", "cloud", "cybersecurity"],
    "India": ["india", "indian", "mumbai", "delhi", "bangalore", "bengaluru", "hyderabad",
              "chennai", "guwahati", "assam", "rupee", "sebi", "rbi", "modi", "bse", "nse"],
    "Business": ["business", "revenue", "profit", "market", "economy", "gdp", "company",
                 "ceo", "founder", "acquisition", "ipo", "funding", "venture", "investment"],
    "Finance": ["crypto", "bitcoin", "ethereum", "stock", "trading", "finance", "bank",
                "interest rate", "inflation", "monetary", "blockchain", "defi", "nft"],
    "Science": ["science", "research", "study", "university", "climate", "space", "nasa",
                "physics", "biology", "health", "medicine", "vaccine", "gene"]
}

def detect_category(title, description=""):
    text = (title + " " + description).lower()
    scores = {cat: 0 for cat in CATEGORY_KEYWORDS}
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                scores[cat] += 1
    top = max(scores, key=scores.get)
    return top if scores[top] > 0 else "Technology"

def detect_region(title, description=""):
    text = (title + " " + description).lower()
    india_kw = CATEGORY_KEYWORDS["India"]
    if any(kw in text for kw in india_kw):
        return "India"
    return "Global"

# ── Time Utilities ─────────────────────────────────────────────────────────────
def now_iso():
    return datetime.now(timezone.utc).isoformat()

def parse_iso(dt_str):
    """Safely parse an ISO datetime string."""
    if not dt_str:
        return datetime.now(timezone.utc)
    try:
        dt_str = dt_str.replace("Z", "+00:00")
        return datetime.fromisoformat(dt_str)
    except Exception:
        return datetime.now(timezone.utc)
