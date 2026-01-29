
import logging
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from typing import Set, List

from crawler.config import VALID_EXTENSIONS, ALLOWED_DOMAINS

logger = logging.getLogger(__name__)

class Parser:
    @staticmethod
    def extract_links(html: str, base_url: str) -> Set[str]:
        """Extract all valid absolute URLs from HTML."""
        links = set()
        soup = BeautifulSoup(html, 'html.parser')
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Clean and join
            full_url = urljoin(base_url, href)
            parsed = urlparse(full_url)
            
            # Filter basics: scheme
            if parsed.scheme not in ['http', 'https']:
                continue
                
            # Filter domains - Strict recursive crawling
            # We only want to crawl recursive pages within allowed domains
            # OR process PDF links from anywhere (though usually we restrict that too)
            
            domain_ok = any(d in parsed.netloc for d in ALLOWED_DOMAINS)
            
            if domain_ok:
                links.add(full_url)
            
        return links

    @staticmethod
    def is_pdf(url: str) -> bool:
        """Check if URL looks like a PDF based on extension."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        return any(path.endswith(ext) for ext in VALID_EXTENSIONS)
