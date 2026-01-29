
import logging
import aiofiles
import os
import shutil
import hashlib
from pathlib import Path
from urllib.parse import urlparse, unquote

from crawler.config import DATA_DIR, MIN_FILE_SIZE_KB, CATEGORIES
from crawler.db import CrawlerDB

logger = logging.getLogger(__name__)

class Pipeline:
    def __init__(self, db: CrawlerDB):
        self.db = db

    def categorize_url(self, url: str) -> str:
        """Determine category from URL keywords."""
        url_lower = url.lower()
        
        # Check against keywords
        for category, keywords in CATEGORIES.items():
            for kw in keywords:
                if kw in url_lower:
                    return category
                    
        return "uncategorized"

    async def download_file(self, session, url: str) -> bool:
        """Download file and save to appropriate category."""
        try:
            # Check if already downloaded
            if self.db.is_document_downloaded(url):
                logger.debug(f"Already downloaded: {url}")
                return True

            category = self.categorize_url(url)
            
            # Create filename from URL
            parsed = urlparse(url)
            filename = unquote(Path(parsed.path).name)
            if not filename.endswith(".pdf"):
                filename += ".pdf"
                
            # Sanitize filename
            filename = "".join(c for c in filename if c.isalnum() or c in (' ', '.', '_', '-')).strip()
            if len(filename) > 200:
                filename = filename[-200:]
                
            # Temporary path
            temp_dir = DATA_DIR / "temp"
            temp_dir.mkdir(exist_ok=True)
            temp_path = temp_dir / filename
            
            # Stream download
            async with session.get(url) as response:
                if response.status != 200:
                    logger.warning(f"Failed download {url}: {response.status}")
                    return False
                
                size = 0
                async with aiofiles.open(temp_path, mode='wb') as f:
                    async for chunk in response.content.iter_chunked(1024 * 64):
                        await f.write(chunk)
                        size += len(chunk)
                        
            # Verify Size
            if size < MIN_FILE_SIZE_KB * 1024:
                logger.warning(f"File too small ({size} bytes): {url}")
                os.remove(temp_path)
                return False

            # Calculate hash to check content duplicates (Optional optimization)
            # For now relying on URL deduplication in DB
            
            # Move to category folder
            target_dir = DATA_DIR / category
            target_dir.mkdir(exist_ok=True)
            target_path = target_dir / filename
            
            # Handle name collision
            counter = 1
            while target_path.exists():
                stem = Path(filename).stem
                target_path = target_dir / f"{stem}_{counter}.pdf"
                counter += 1
                
            shutil.move(str(temp_path), str(target_path))
            
            # Log to DB
            self.db.log_document(url, str(target_path), category, size)
            logger.info(f"Downloaded [{category}]: {filename}")
            
            return True

        except Exception as e:
            logger.error(f"Download error {url}: {e}")
            return False
