"""
EPC Document Collection Agent
Main agentic orchestrator for autonomous document discovery and collection
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import List, Set, Optional
from urllib.parse import urljoin, urlparse
import json

from playwright.async_api import async_playwright, Page, Browser
from duckduckgo_search import DDGS
from bs4 import BeautifulSoup

from config import (
    SEARCH_QUERIES, SEARCH_RESULTS_PER_QUERY, SEARCH_DELAY,
    MAX_PAGES_PER_RESULT, BROWSER_HEADLESS, BROWSER_TIMEOUT,
    TARGET_DOMAINS, VALID_EXTENSIONS, LOGS_DIR, DATA_DIR
)
from downloader import DocumentDownloader
from categorizer import DocumentCategorizer

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / "epc_agent.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class EPCAgent:
    """
    Autonomous agent for discovering and collecting EPC documents
    
    The agent:
    1. Searches the web for EPC-related queries
    2. Visits result pages using browser automation
    3. Identifies PDF links on pages
    4. Downloads valid PDFs
    5. Categorizes them into infrastructure types
    """
    
    def __init__(self, headless: bool = BROWSER_HEADLESS):
        self.headless = headless
        self.downloader = DocumentDownloader()
        self.categorizer = DocumentCategorizer()
        
        # Track visited URLs to avoid duplicates
        self.visited_urls: Set[str] = set()
        self.processed_pdfs: Set[str] = set()
        
        # Statistics
        self.stats = {
            "searches_performed": 0,
            "pages_visited": 0,
            "pdfs_found": 0,
            "pdfs_downloaded": 0,
            "pdfs_categorized": 0,
            "errors": 0
        }
        
        # Load previous state if exists
        self._load_state()
    
    def _load_state(self):
        """Load previous agent state"""
        state_file = DATA_DIR / "agent_state.json"
        if state_file.exists():
            try:
                with open(state_file, 'r') as f:
                    state = json.load(f)
                    self.visited_urls = set(state.get("visited_urls", []))
                    self.processed_pdfs = set(state.get("processed_pdfs", []))
                    logger.info(f"Loaded state: {len(self.visited_urls)} visited URLs")
            except Exception as e:
                logger.error(f"Error loading state: {e}")
    
    def _save_state(self):
        """Save agent state"""
        state_file = DATA_DIR / "agent_state.json"
        try:
            state = {
                "visited_urls": list(self.visited_urls),
                "processed_pdfs": list(self.processed_pdfs),
                "stats": self.stats,
                "timestamp": time.time()
            }
            with open(state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving state: {e}")
    
    def search_web(self, query: str, max_results: int = SEARCH_RESULTS_PER_QUERY) -> List[dict]:
        """
        Search the web using DuckDuckGo with rate limit handling
        
        Args:
            query: Search query
            max_results: Maximum results to return
            
        Returns:
            List of search results with title, link, snippet
        """
        try:
            logger.info(f" Searching: {query}")
            
            # Try with increased timeout and region
            with DDGS(timeout=20) as ddgs:
                results = list(ddgs.text(
                    query, 
                    max_results=max_results,
                    region='in-en'  # India region
                ))
            
            self.stats["searches_performed"] += 1
            logger.info(f"Found {len(results)} results")
            
            return results
            
        except Exception as e:
            error_str = str(e).lower()
            
            if 'ratelimit' in error_str:
                logger.warning(f"Rate limit hit. Waiting 30 seconds before retry...")
                time.sleep(30)
                
                # Try one more time with longer delay
                try:
                    with DDGS(timeout=20) as ddgs:
                        results = list(ddgs.text(query, max_results=max_results))
                    
                    self.stats["searches_performed"] += 1
                    logger.info(f"Found {len(results)} results (after retry)")
                    return results
                    
                except Exception as retry_error:
                    logger.error(f"Search failed after retry: {retry_error}")
                    logger.info(" Tip: Try running with longer delays or use direct URLs")
                    self.stats["errors"] += 1
                    return []
            else:
                logger.error(f"Search failed for '{query}': {e}")
                self.stats["errors"] += 1
                return []
    
    async def extract_pdf_links(self, page: Page, base_url: str) -> List[str]:
        """
        Extract PDF links from a page
        
        Args:
            page: Playwright page object
            base_url: Base URL for resolving relative links
            
        Returns:
            List of absolute PDF URLs
        """
        pdf_links = []
        
        try:
            # Get page content
            content = await page.content()
            soup = BeautifulSoup(content, 'lxml')
            
            # Find all links
            for link in soup.find_all('a', href=True):
                href = link['href']
                
                # Convert to absolute URL
                absolute_url = urljoin(base_url, href)
                
                # Check if it's a PDF
                if any(absolute_url.lower().endswith(ext) for ext in VALID_EXTENSIONS):
                    if absolute_url not in self.processed_pdfs:
                        pdf_links.append(absolute_url)
                
                # Check for PDF in link text or title
                elif 'pdf' in href.lower() or 'download' in href.lower():
                    link_text = link.get_text().lower()
                    if 'pdf' in link_text or 'download' in link_text:
                        if absolute_url not in self.processed_pdfs:
                            pdf_links.append(absolute_url)
            
            # Also check for PDF links in onclick handlers and buttons
            for element in soup.find_all(['button', 'div', 'span']):
                onclick = element.get('onclick', '')
                if 'pdf' in onclick.lower():
                    # Try to extract URL from onclick
                    import re
                    urls = re.findall(r'https?://[^\s\'"]+\.pdf', onclick)
                    pdf_links.extend([url for url in urls if url not in self.processed_pdfs])
            
            logger.info(f"Found {len(pdf_links)} PDF links on page")
            
        except Exception as e:
            logger.error(f"Error extracting PDF links: {e}")
        
        return list(set(pdf_links))  # Remove duplicates
    
    async def visit_page(self, browser: Browser, url: str) -> List[str]:
        """
        Visit a page and extract PDF links
        
        Args:
            browser: Playwright browser instance
            url: URL to visit
            
        Returns:
            List of PDF URLs found
        """
        if url in self.visited_urls:
            logger.debug(f"Skipping already visited: {url}")
            return []
        
        try:
            logger.info(f" Visiting: {url}")
            
            page = await browser.new_page()
            
            # Navigate to page
            await page.goto(url, wait_until='networkidle', timeout=BROWSER_TIMEOUT)
            
            # Wait a bit for dynamic content
            await page.wait_for_timeout(2000)
            
            # Extract PDF links
            pdf_links = await self.extract_pdf_links(page, url)
            
            await page.close()
            
            self.visited_urls.add(url)
            self.stats["pages_visited"] += 1
            
            return pdf_links
            
        except Exception as e:
            logger.error(f"Error visiting {url}: {e}")
            self.stats["errors"] += 1
            return []
    
    async def process_search_result(self, browser: Browser, result: dict) -> List[str]:
        """
        Process a single search result
        
        Args:
            browser: Playwright browser instance
            result: Search result dictionary
            
        Returns:
            List of PDF URLs discovered
        """
        url = result.get('link') or result.get('href')
        if not url:
            return []
        
        # Check if it's a priority domain
        parsed = urlparse(url)
        is_priority = any(domain in parsed.netloc for domain in TARGET_DOMAINS)
        
        if is_priority:
            logger.info(f" Priority domain: {parsed.netloc}")
        
        # Visit the page
        pdf_links = await self.visit_page(browser, url)
        
        return pdf_links
    
    def download_and_categorize(self, pdf_url: str) -> bool:
        """
        Download and categorize a PDF
        
        Args:
            pdf_url: URL of PDF to download
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Mark as processed
            self.processed_pdfs.add(pdf_url)
            
            # Download
            temp_path = self.downloader.download_pdf(pdf_url)
            
            if not temp_path:
                return False
            
            self.stats["pdfs_downloaded"] += 1
            
            # Categorize and move
            final_path = self.categorizer.categorize_and_move(temp_path)
            
            self.stats["pdfs_categorized"] += 1
            
            # Mark in tracker
            category = final_path.parent.name
            self.downloader.mark_as_downloaded(pdf_url, final_path, category)
            
            logger.info(f" Successfully processed: {final_path.name} → {category}/")
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_url}: {e}")
            self.stats["errors"] += 1
            return False
    
    async def run_search_cycle(self, query: str):
        """
        Run a complete search cycle for a query
        
        Args:
            query: Search query to execute
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"Starting search cycle for: '{query}'")
        logger.info(f"{'='*60}\n")
        
        # Search
        results = self.search_web(query)
        
        if not results:
            return
        
        # Process results with browser automation
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            
            for i, result in enumerate(results, 1):
                logger.info(f"\n--- Result {i}/{len(results)} ---")
                
                # Visit page and extract PDFs
                pdf_links = await self.process_search_result(browser, result)
                
                self.stats["pdfs_found"] += len(pdf_links)
                
                # Download and categorize PDFs
                for pdf_url in pdf_links:
                    self.download_and_categorize(pdf_url)
                
                # Small delay between pages
                await asyncio.sleep(2)
            
            await browser.close()
        
        # Save state after each search cycle
        self._save_state()
    
    async def run(self, queries: Optional[List[str]] = None, continuous: bool = False):
        """
        Run the agent
        
        Args:
            queries: List of search queries (uses default if None)
            continuous: If True, run indefinitely
        """
        if queries is None:
            queries = SEARCH_QUERIES
        
        logger.info(f"\n{'='*60}")
        logger.info(f"EPC Document Collection Agent Starting")
        logger.info(f"Total queries: {len(queries)}")
        logger.info(f"Continuous mode: {continuous}")
        logger.info(f"{'='*60}\n")
        
        iteration = 0
        
        while True:
            iteration += 1
            logger.info(f"\n Iteration {iteration}")
            
            for query in queries:
                try:
                    await self.run_search_cycle(query)
                    
                    # Delay between searches
                    logger.info(f"Waiting {SEARCH_DELAY}s before next search...")
                    await asyncio.sleep(SEARCH_DELAY)
                    
                except KeyboardInterrupt:
                    logger.info("\n  Interrupted by user")
                    self.print_stats()
                    return
                
                except Exception as e:
                    logger.error(f"Error in search cycle: {e}")
                    self.stats["errors"] += 1
            
            # Print stats after each iteration
            self.print_stats()
            
            if not continuous:
                break
            
            logger.info(f"\n✓ Iteration {iteration} complete. Starting next iteration...\n")
    
    def print_stats(self):
        """Print agent statistics"""
        download_stats = self.downloader.get_stats()
        
        logger.info(f"\n{'='*60}")
        logger.info("AGENT STATISTICS")
        logger.info(f"{'='*60}")
        logger.info(f"Searches performed: {self.stats['searches_performed']}")
        logger.info(f"Pages visited: {self.stats['pages_visited']}")
        logger.info(f"PDF links found: {self.stats['pdfs_found']}")
        logger.info(f"PDFs downloaded: {self.stats['pdfs_downloaded']}")
        logger.info(f"PDFs categorized: {self.stats['pdfs_categorized']}")
        logger.info(f"Total files stored: {download_stats['total_files']}")
        logger.info(f"Total size: {download_stats['total_size_gb']:.2f} GB")
        logger.info(f"Errors encountered: {self.stats['errors']}")
        logger.info(f"{'='*60}\n")
        
        # Category breakdown
        logger.info("Category Breakdown:")
        for category_dir in DATA_DIR.glob("*/"):
            if category_dir.is_dir() and category_dir.name not in ["temp", "logs"]:
                pdf_count = len(list(category_dir.glob("*.pdf")))
                if pdf_count > 0:
                    category_size = sum(f.stat().st_size for f in category_dir.glob("*.pdf"))
                    logger.info(f"  {category_dir.name}: {pdf_count} files ({category_size / (1024*1024):.1f} MB)")
        logger.info("")


async def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="EPC Document Collection Agent")
    parser.add_argument("--continuous", action="store_true", help="Run continuously")
    parser.add_argument("--headless", action="store_true", default=True, help="Run browser in headless mode")
    parser.add_argument("--queries", nargs="+", help="Custom search queries")
    
    args = parser.parse_args()
    
    # Setup directories
    from config import setup_directories
    setup_directories()
    
    # Create and run agent
    agent = EPCAgent(headless=args.headless)
    
    try:
        await agent.run(queries=args.queries, continuous=args.continuous)
    except KeyboardInterrupt:
        logger.info("\n  Shutting down...")
    finally:
        agent.print_stats()
        agent._save_state()


if __name__ == "__main__":
    asyncio.run(main())