"""
Configuration module for EPC Document Agent
Centralizes all settings, categories, and search queries
"""

import os
from pathlib import Path
from typing import Dict, List

# Base directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Download settings
MAX_FILE_SIZE_MB = 50  # Maximum PDF size to download
MIN_FILE_SIZE_KB = 10  # Minimum PDF size to consider valid
DOWNLOAD_TIMEOUT = 60  # Seconds
MAX_RETRIES = 3
RETRY_DELAY = 2  # Seconds

# Browser settings
BROWSER_HEADLESS = True
BROWSER_TIMEOUT = 30000  # milliseconds
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# Search settings
SEARCH_RESULTS_PER_QUERY = 10  # Reduced to avoid rate limits
SEARCH_DELAY = 5  # Increased delay between searches
MAX_PAGES_PER_RESULT = 5  # Max pages to explore per search result

# Rate limiting
REQUESTS_PER_MINUTE = 30
DELAY_BETWEEN_DOWNLOADS = 1  # Seconds

# Infrastructure categories with keywords for classification
CATEGORIES: Dict[str, List[str]] = {
    "roads": [
        "road", "highway", "expressway", "bridge", "flyover", "underpass",
        "pavement", "bitumen", "asphalt", "nhai", "pwd", "morth",
        "toll", "nh", "sh", "national highway", "state highway"
    ],
    "railways": [
        "railway", "rail", "metro", "station", "track", "locomotive",
        "coach", "wagon", "signaling", "electrification", "ircon",
        "rites", "railtel", "indian railways", "suburban rail"
    ],
    "construction": [
        "building", "construction", "residential", "commercial", "housing",
        "apartment", "tower", "foundation", "structure", "rcc", "concrete",
        "steel structure", "civil work", "architectural", "structural"
    ],
    "power": [
        "power", "electricity", "transmission", "distribution", "substation",
        "transformer", "grid", "solar", "thermal", "hydro", "wind",
        "renewable", "ntpc", "pgcil", "genco", "discom", "power plant"
    ],
    "water": [
        "water", "sewage", "drainage", "pipeline", "dam", "reservoir",
        "irrigation", "canal", "treatment plant", "wtp", "stp",
        "pumping station", "water supply", "sanitation", "jal jeevan"
    ]
}

# Search queries targeting Indian infrastructure EPC documents
SEARCH_QUERIES = [
    # General EPC and tender queries
    "india epc tender pdf",
    "indian infrastructure project tender document",
    "india construction tender pdf",
    "epc contract india infrastructure",
    "india government tender specification pdf",
    "bid document india infrastructure pdf",
    
    # Roads and highways
    "nhai tender document pdf",
    "india highway construction tender",
    "pwd road tender specification pdf",
    "bridge construction tender india pdf",
    "national highway project tender",
    
    # Railways and metro
    "indian railways tender document pdf",
    "metro rail tender specification india",
    "railway electrification tender pdf",
    "ircon tender document",
    
    # Power sector
    "power plant tender india pdf",
    "solar project tender specification india",
    "transmission line tender document pdf",
    "ntpc tender pdf",
    "substation construction tender india",
    
    # Water and irrigation
    "water supply project tender india pdf",
    "sewage treatment plant tender pdf",
    "dam construction tender india",
    "irrigation project tender document",
    
    # Construction
    "building construction tender india pdf",
    "residential project tender specification",
    "commercial complex tender document india",
    
    # BOQ and technical specs
    "boq india infrastructure pdf",
    "technical specification tender india pdf",
    "detailed project report india infrastructure",
]

# Government portals and known EPC document sources
TARGET_DOMAINS = [
    "eprocure.gov.in",
    "cppp.gov.in",
    "etenders.gov.in",
    "nhai.gov.in",
    "indianrailways.gov.in",
    "ntpc.co.in",
    "pgcil.in",
    "nhidcl.com",
    "rites.com",
    "ircon.org",
]

# File extensions to target
VALID_EXTENSIONS = [".pdf"]

# Duplicate detection
TRACK_DOWNLOADS = True  # Keep track of downloaded files to avoid duplicates
HASH_ALGORITHM = "md5"  # For duplicate detection

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = LOGS_DIR / "epc_agent.log"

# Database for tracking (simple JSON for now, can be upgraded to SQLite)
DOWNLOAD_DB = DATA_DIR / "downloads.json"

def setup_directories():
    """Create necessary directory structure"""
    # Create data directories for each category
    for category in CATEGORIES.keys():
        category_dir = DATA_DIR / category
        category_dir.mkdir(parents=True, exist_ok=True)
    
    # Create unknown category
    (DATA_DIR / "unknown").mkdir(parents=True, exist_ok=True)
    
    # Create logs directory
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"✓ Directory structure created at {DATA_DIR}")

def get_category_keywords(category: str) -> List[str]:
    """Get keywords for a specific category"""
    return CATEGORIES.get(category, [])

def get_all_categories() -> List[str]:
    """Get list of all categories"""
    return list(CATEGORIES.keys()) + ["unknown"]

if __name__ == "__main__":
    setup_directories()
    print(f"Configuration loaded successfully")
    print(f"Categories: {', '.join(CATEGORIES.keys())}")
    print(f"Total search queries: {len(SEARCH_QUERIES)}")