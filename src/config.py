"""
Configuration for Jira scraping and transformation pipeline.
"""
import os
from pathlib import Path

# Base paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
CHECKPOINT_FILE = PROJECT_ROOT / "checkpoint.json"
LOG_FILE = PROJECT_ROOT / "pipeline.log"

# Jira configuration
JIRA_BASE_URL = "https://issues.apache.org/jira"
JIRA_SEARCH_API = f"{JIRA_BASE_URL}/rest/api/2/search"
JIRA_ISSUE_API = f"{JIRA_BASE_URL}/rest/api/2/issue"

# Projects to scrape
PROJECTS = ["HADOOP", "SPARK", "KAFKA"]

# Scraping configuration
PAGE_SIZE = 50  # Number of issues per page
MAX_RETRIES = 5  # Maximum retry attempts
BACKOFF_BASE_SECONDS = 2  # Base seconds for exponential backoff
REQUEST_TIMEOUT = 30  # Timeout in seconds for HTTP requests
RATE_LIMIT_WAIT = 60  # Wait time for 429 errors

# Field configuration
MAX_DESCRIPTION_LENGTH = 50000  # Maximum characters for description
MAX_COMMENT_LENGTH = 10000  # Maximum characters per comment

# Transformer configuration
MIN_SUMMARY_LENGTH = 50  # Minimum characters for summary
MAX_SUMMARY_LENGTH = 500  # Maximum characters for summary
NUM_QNA_PAIRS = 5  # Number of Q&A pairs to generate

# Issue type classifications
ISSUE_TYPE_MAPPING = {
    "bug": ["bug", "error", "exception", "defect", "fault"],
    "feature": ["feature", "enhancement", "new feature"],
    "improvement": ["improvement", "optimize", "optimization"],
    "documentation": ["documentation", "doc", "docs"],
    "task": ["task", "subtask", "sub-task"],
}

# HTTP Headers
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}

# Ensure directories exist
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)