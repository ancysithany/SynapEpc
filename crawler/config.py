
import os
from pathlib import Path
from typing import Dict, List, Set

# Base directories
BASE_DIR = Path(os.getcwd())
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Database
DB_PATH = DATA_DIR / "crawler.db"

# Crawling Limits
MAX_DEPTH = 3                      # How deep to crawl from seed
MAX_CONCURRENCY_PER_DOMAIN = 2     # Politeness: requests in parallel per domain
GLOBAL_CONCURRENCY = 10            # Total parallel requests
REQUEST_TIMEOUT = 30               # Seconds
TOTAL_STORAGE_LIMIT_GB = 10        # Stop after 10GB
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"

# Retry Settings
MAX_RETRIES = 3
RETRY_DELAY_BASE = 2               # Exponential backoff base

# File Settings
VALID_EXTENSIONS: Set[str] = {".pdf"}
MIN_FILE_SIZE_KB = 50
MAX_FILE_SIZE_MB = 100

# Infrastructure Categories (Keywords)
CATEGORIES: Dict[str, List[str]] = {
    "roads": [
        "road", "highway", "expressway", "bridge", "flyover", "pavement", "nhai", "morth", "pwd", "toll"
    ],
    "railways": [
        "railway", "period", "metro", "station", "track", "signaling", "locomotive", "ircon", "rites"
    ],
    "construction": [
        "construction", "building", "residential", "housing", "complex", "civil", "structure", "foundation"
    ],
    "urban_infra": [
        "smart city", "urban", "sewage", "drainage", "water supply", "pipeline", "municipality", "development authority"
    ],
    "power": [
        "power", "transmission", "substation", "grid", "electricity", "solar", "hydro", "thermal"
    ]
}

# Seed URLs - Entry points for crawling
SEEDS: List[str] = [
    "https://nhai.gov.in/",
    "https://eprocure.gov.in/eprocure/app",
    "https://tender.gov.in/",
    "https://indianrailways.gov.in/",
    "https://www.ntpc.co.in/",
    "https://www.pgcil.in/",
    "https://www.nbccindia.com/",
    "https://cpwd.gov.in/",
    "https://morth.nic.in/",
    "https://www.rites.com/",
    "https://ircon.org/",
    "https://rvnl.org/",
    "https://nhidcl.com/",
]

# Domains to stay within (derived from seeds + known trusted domains)
ALLOWED_DOMAINS: Set[str] = {
    "gov.in", "nic.in", "nhai.gov.in", "ntpc.co.in", "pgcil.in", 
    "nbccindia.com", "rites.com", "ircon.org", "rvnl.org", "nhidcl.com"
}
