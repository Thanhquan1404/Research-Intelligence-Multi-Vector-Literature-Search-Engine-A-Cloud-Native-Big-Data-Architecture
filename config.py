"""Shared constants and data directories for the 3-source document pipeline."""
from pathlib import Path

BASE_DIR      = Path(__file__).resolve().parent
DATA_DIR      = BASE_DIR / "data"
HEALTH_DIR    = DATA_DIR / "health"
URLS_DIR      = DATA_DIR / "post_urls"
RAW_DIR       = DATA_DIR / "raw_responses"
EXTRACTED_DIR = DATA_DIR / "extracted"

# ── arXiv processing (Step 4) ────────────────────────────────────────────
ARXIV_PROCESS_DIR  = DATA_DIR / "arxiv_processing"
ARXIV_SUMMARY_JSON = ARXIV_PROCESS_DIR / "_summary.json"
ARXIV_SUMMARY_CSV  = ARXIV_PROCESS_DIR / "_summary.csv"

for d in (DATA_DIR, HEALTH_DIR, URLS_DIR, RAW_DIR, EXTRACTED_DIR, ARXIV_PROCESS_DIR):
    d.mkdir(parents=True, exist_ok=True)

TIMEOUT      = 30
PDF_TIMEOUT  = 90
USER_AGENT   = "AISegmentationPipeline/1.0 (research; mailto:you@example.org)"

# ── testing cap ────────────────────────────────────────────────────────────
PER_SOURCE_LIMIT = 30

# ── AI relevance configuration ────────────────────────────────────────────
ARXIV_CATEGORIES   = ["cs.AI", "cs.LG", "cs.CL"]
SE_TAGS            = ["artificial-intelligence", "machine-learning",
                      "large-language-model", "huggingface-transformers"]
MASTODON_TAGS      = ["ai", "artificialintelligence", "machinelearning", "llm"]
MASTODON_INSTANCES = ["mastodon.social", "fosstodon.org", "hachyderm.io"]

# ── document-access behaviour ─────────────────────────────────────────────
ARXIV_PDF_TEMPLATE   = "https://arxiv.org/pdf/{id}.pdf"
ARXIV_SLEEP_SECONDS  = 3
SE_FILTER            = "withbody"

# ── HTML extraction behaviour ────────────────────────────────────────────
MASTODON_STRIP_SELECTORS = [
    "a.mention", "a.hashtag", "p.quote-inline",
    "span.invisible", "span.ellipsis",
]
MASTODON_URL_MODE = "domain"
SE_URL_MODE       = "keep"
STRIP_CODE_BLOCKS = True

# ── arXiv quality-gate thresholds ────────────────────────────────────────
ARXIV_MIN_TOTAL_CHARS      = 1000    # below → quarantined
ARXIV_MIN_ABSTRACT_CHARS   = 100     # below → flagged
ARXIV_MIN_CORE_RATIO       = 0.15    # core body / total extracted
ARXIV_MAX_UNKNOWN_SECTIONS = 5       # raised from 2 → tolerates fine-grained outlines