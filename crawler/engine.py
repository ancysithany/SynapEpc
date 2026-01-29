
import asyncio
import logging
import random
from urllib.parse import urlparse

from crawler.config import (
    SEEDS, MAX_DEPTH, GLOBAL_CONCURRENCY, MAX_CONCURRENCY_PER_DOMAIN,
    RETRY_DELAY_BASE
)
from crawler.db import CrawlerDB
from crawler.fetcher import HybridFetcher
from crawler.parser import Parser
from crawler.pipeline import Pipeline

logger = logging.getLogger(__name__)

class Engine:
    def __init__(self):
        self.db = CrawlerDB()
        self.fetcher = HybridFetcher()
        self.pipeline = Pipeline(self.db)
        self.running = False
        self.active_tasks = 0
        self.domain_locks = {} # Semaphore per domain

    async def start(self):
        """Start the crawler engine."""
        logger.info("Starting Crawler Engine...")
        await self.fetcher.start()
        self.running = True
        
        # Seed the queue
        for seed in SEEDS:
            self.db.add_to_queue(seed, depth=0, priority=100)
            
        # Start workers
        workers = [asyncio.create_task(self.worker(i)) for i in range(GLOBAL_CONCURRENCY)]
        await asyncio.gather(*workers)
        
        await self.fetcher.stop()
        logger.info("Crawler finished.")

    def _get_domain_lock(self, url: str):
        domain = urlparse(url).netloc
        if domain not in self.domain_locks:
            self.domain_locks[domain] = asyncio.Semaphore(MAX_CONCURRENCY_PER_DOMAIN)
        return self.domain_locks[domain]

    async def worker(self, worker_id: int):
        """Worker loop."""
        logger.info(f"Worker {worker_id} started.")
        while self.running:
            # Get next batch
            batch = self.db.pop_from_queue(batch_size=1)
            
            if not batch:
                # Wait a bit if queue is empty
                await asyncio.sleep(2)
                # Check termination condition: no active tasks and empty queue
                if self.active_tasks == 0 and self.db.get_stats()['queue_size'] == 0:
                    self.running = False
                continue

            url, depth = batch[0]
            self.active_tasks += 1
            
            try:
                # Per-domain rate limiting
                lock = self._get_domain_lock(url)
                async with lock:
                    # Random delay for politeness
                    await asyncio.sleep(random.uniform(0.5, 1.5))
                    await self.process_url(url, depth)
            except Exception as e:
                logger.error(f"Worker error processing {url}: {e}")
            finally:
                self.active_tasks -= 1

    async def process_url(self, url: str, depth: int):
        """Process a single URL."""
        # 1. Check content type (Head request)
        if Parser.is_pdf(url):
             await self.pipeline.download_file(self.fetcher.session, url)
             self.db.mark_visited(url, 200, "application/pdf")
             return

        # 2. Fetch content
        content, content_type = await self.fetcher.fetch(url)
        
        if content_type == "application/pdf":
             await self.pipeline.download_file(self.fetcher.session, url)
             self.db.mark_visited(url, 200, "application/pdf")
             return

        if not content:
            self.db.mark_visited(url, 500, "error")
            return

        # 3. Parse and Queue Links
        if depth < MAX_DEPTH:
            links = Parser.extract_links(content, url)
            new_count = 0
            for link in links:
                if not self.db.is_visited(link) and not self.db.is_queued(link):
                    # Priority logic: give PDFs higher priority
                    priority = 50 if Parser.is_pdf(link) else 10
                    # Decay priority with depth
                    priority -= depth
                    
                    self.db.add_to_queue(link, depth + 1, priority)
                    new_count += 1
            
            logger.info(f"Processed {url} (Depth {depth}): Found {new_count} new links.")

        self.db.mark_visited(url, 200, "text/html")
