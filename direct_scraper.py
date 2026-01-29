"""
Direct Portal Scraper - Alternative to Search-Based Collection
Directly scrapes known Indian government EPC portals without search API dependencies
"""

import asyncio
import logging
from pathlib import Path
from typing import List
from urllib.parse import urljoin

from playwright.async_api import async_playwright, Page
from bs4 import BeautifulSoup

from downloader import DocumentDownloader
from categorizer import DocumentCategorizer
from config import BROWSER_HEADLESS, BROWSER_TIMEOUT, DATA_DIR, LOGS_DIR

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / "direct_scraper.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# Known Indian government EPC portals
KNOWN_PORTALS = [
    {
        "name": "NHAI eProcurement",
        "url": "https://eprocure.nhai.gov.in/",
        "type": "roads"
    },
    {
        "name": "CPPP eProcure",
        "url": "https://eprocure.gov.in/eprocure/app",
        "type": "general"
    },
    {
        "name": "GeM (Government e-Marketplace)",
        "url": "https://gem.gov.in/",
        "type": "general"
    },
    {
        "name": "Indian Railways eTendering",
        "url": "https://www.ireps.gov.in/",
        "type": "railways"
    },
    {
        "name": "NTPC Tenders",
        "url": "https://www.ntpc.co.in/tenders",
        "type": "power"
    },
    {
        "name": "PGCIL Tenders",
        "url": "https://www.powergridindia.com/tenders",
        "type": "power"
    },
]

# Common URL patterns for tender documents
TENDER_URL_PATTERNS = [
    "/tender",
    "/tenders",
    "/download",
    "/documents",
    "/specifications",
    ".pdf",
    "NIT",  # Notice Inviting Tender
    "BOQ",  # Bill of Quantities
]


class DirectPortalScraper:
    """
    Scrapes PDFs directly from known government portals
    No search API dependency - more reliable but limited to known sources
    """
    
    def __init__(self, headless: bool = BROWSER_HEADLESS):
        self.headless = headless
        self.downloader = DocumentDownloader()
        self.categorizer = DocumentCategorizer()
        
        self.stats = {
            "portals_visited": 0,
            "pdfs_found": 0,
            "pdfs_downloaded": 0,
            "errors": 0
        }
    
    async def extract_pdf_links(self, page: Page, base_url: str) -> List[str]:
        """Extract PDF links from page"""
        pdf_links = []
        
        try:
            content = await page.content()
            soup = BeautifulSoup(content, 'lxml')
            
            # Find all links
            for link in soup.find_all('a', href=True):
                href = link['href']
                absolute_url = urljoin(base_url, href)
                
                # Check if it's a PDF
                if absolute_url.lower().endswith('.pdf'):
                    pdf_links.append(absolute_url)
                    
                # Check for tender-related links
                elif any(pattern.lower() in href.lower() for pattern in TENDER_URL_PATTERNS):
                    link_text = link.get_text().lower()
                    if 'pdf' in link_text or 'download' in link_text:
                        pdf_links.append(absolute_url)
            
            logger.info(f"Found {len(pdf_links)} PDF links")
            
        except Exception as e:
            logger.error(f"Error extracting links: {e}")
        
        return list(set(pdf_links))
    
    async def scrape_portal(self, portal_info: dict):
        """Scrape a single portal"""
        portal_name = portal_info["name"]
        portal_url = portal_info["url"]
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping: {portal_name}")
        logger.info(f"URL: {portal_url}")
        logger.info(f"{'='*60}\n")
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=self.headless)
                page = await browser.new_page()
                
                # Navigate to portal
                logger.info(f"Visiting {portal_url}...")
                await page.goto(portal_url, wait_until='networkidle', timeout=BROWSER_TIMEOUT)
                await page.wait_for_timeout(3000)
                
                # Extract PDF links
                pdf_links = await self.extract_pdf_links(page, portal_url)
                self.stats["pdfs_found"] += len(pdf_links)
                
                # Download PDFs
                for pdf_url in pdf_links[:10]:  # Limit per portal
                    logger.info(f"Downloading: {pdf_url}")
                    
                    temp_path = self.downloader.download_pdf(pdf_url)
                    
                    if temp_path:
                        # Categorize based on portal type if possible
                        final_path = self.categorizer.categorize_and_move(temp_path)
                        category = final_path.parent.name
                        self.downloader.mark_as_downloaded(pdf_url, final_path, category)
                        
                        self.stats["pdfs_downloaded"] += 1
                        logger.info(f"✓ Downloaded: {final_path.name} → {category}/")
                    
                    await asyncio.sleep(2)
                
                await browser.close()
                self.stats["portals_visited"] += 1
                
        except Exception as e:
            logger.error(f"Error scraping {portal_name}: {e}")
            self.stats["errors"] += 1
    
    async def run(self):
        """Run the scraper on all known portals"""
        logger.info(f"\n{'='*60}")
        logger.info("Direct Portal Scraper Starting")
        logger.info(f"Portals to scrape: {len(KNOWN_PORTALS)}")
        logger.info(f"{'='*60}\n")
        
        for portal in KNOWN_PORTALS:
            try:
                await self.scrape_portal(portal)
                await asyncio.sleep(5)  # Delay between portals
                
            except KeyboardInterrupt:
                logger.info("\n  Interrupted by user")
                break
                
            except Exception as e:
                logger.error(f"Error: {e}")
                self.stats["errors"] += 1
        
        self.print_stats()
    
    def print_stats(self):
        """Print scraper statistics"""
        download_stats = self.downloader.get_stats()
        
        logger.info(f"\n{'='*60}")
        logger.info("SCRAPER STATISTICS")
        logger.info(f"{'='*60}")
        logger.info(f"Portals visited: {self.stats['portals_visited']}")
        logger.info(f"PDF links found: {self.stats['pdfs_found']}")
        logger.info(f"PDFs downloaded: {self.stats['pdfs_downloaded']}")
        logger.info(f"Total size: {download_stats['total_size_gb']:.2f} GB")
        logger.info(f"Errors: {self.stats['errors']}")
        logger.info(f"{'='*60}\n")


async def main():
    """Main entry point"""
    from config import setup_directories
    setup_directories()
    
    scraper = DirectPortalScraper(headless=True)
    
    try:
        await scraper.run()
    except KeyboardInterrupt:
        logger.info("\n  Shutting down...")
    finally:
        scraper.print_stats()


if __name__ == "__main__":
    asyncio.run(main())