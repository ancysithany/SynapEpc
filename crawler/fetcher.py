
import asyncio
import logging
import aiohttp
from typing import Optional, Tuple
from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from crawler.config import USER_AGENT, REQUEST_TIMEOUT

logger = logging.getLogger(__name__)

class HybridFetcher:
    def __init__(self):
        self.session: Optional[aiohttp.ClientSession] = None
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None

    async def start(self):
        """Initialize resources."""
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        self.session = aiohttp.ClientSession(
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            trust_env=True
        )

    async def stop(self):
        """Cleanup resources."""
        if self.session:
            await self.session.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def fetch(self, url: str) -> Tuple[Optional[str], str]:
        """
        Fetch URL content. Tries aiohttp first, falls back to Playwright.
        Returns (content, content_type) or (None, "") on failure.
        """
        if not self.session:
            await self.start()

        # Try aiohttp first
        try:
            async with self.session.get(url, allow_redirects=True) as response:
                content_type = response.headers.get("Content-Type", "").lower()
                
                # If PDF, return bytes/url to be handled by downloader, or just return headers
                # For this fetcher, we are primarily looking for HTML crawling interactions.
                # If it's a PDF, we might want to return a specific signal.
                if "application/pdf" in content_type:
                    return None, "application/pdf"

                if response.status == 200:
                    text = await response.text()
                    return text, "text/html"
                elif response.status in [403, 401, 503]:
                    logger.warning(f"Got {response.status} for {url}, trying Playwright fallback.")
                else:
                    logger.error(f"Failed to fetch {url}: {response.status}")
                    return None, ""
        except Exception as e:
            logger.warning(f"aiohttp failed for {url}: {e}. Trying Playwright.")

        # Fallback to Playwright
        return await self._fetch_with_playwright(url)

    async def _fetch_with_playwright(self, url: str) -> Tuple[Optional[str], str]:
        """Fetch using Playwright for JS-heavy or protected pages."""
        try:
            if not self.playwright:
                self.playwright = await async_playwright().start()
                self.browser = await self.playwright.chromium.launch(headless=True)
                self.context = await self.browser.new_context(user_agent=USER_AGENT)

            page = await self.context.new_page()
            try:
                # Wait for network idle to ensure JS loads
                response = await page.goto(url, wait_until="domcontentloaded", timeout=REQUEST_TIMEOUT * 1000)
                
                if not response:
                    return None, ""
                
                # Check for PDF
                content_type = response.headers.get("content-type", "")
                if "application/pdf" in content_type:
                     return None, "application/pdf"

                content = await page.content()
                return content, "text/html"
            finally:
                await page.close()
                
        except Exception as e:
            logger.error(f"Playwright failed for {url}: {e}")
            return None, ""

    async def get_content_type(self, url: str) -> str:
        """Head request to check content type."""
        if not self.session:
            await self.start()
        try:
            async with self.session.head(url, allow_redirects=True) as response:
                return response.headers.get("Content-Type", "").lower()
        except:
            return ""
