"""
Document Downloader Module
Handles downloading PDFs with retry logic, validation, and duplicate detection
"""

import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Optional, Dict
from urllib.parse import urlparse, unquote

import requests
from tenacity import retry, stop_after_attempt, wait_exponential
from tqdm import tqdm

from config import (
    MAX_FILE_SIZE_MB, MIN_FILE_SIZE_KB, DOWNLOAD_TIMEOUT,
    MAX_RETRIES, DATA_DIR, DOWNLOAD_DB, HASH_ALGORITHM,
    DELAY_BETWEEN_DOWNLOADS
)

logger = logging.getLogger(__name__)


class DownloadTracker:
    """Tracks downloaded files to avoid duplicates"""
    
    def __init__(self, db_path: Path = DOWNLOAD_DB):
        self.db_path = db_path
        self.downloads = self._load_db()
    
    def _load_db(self) -> Dict:
        """Load download database"""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading download DB: {e}")
                return {"files": {}, "urls": {}}
        return {"files": {}, "urls": {}}
    
    def _save_db(self):
        """Save download database"""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.db_path, 'w') as f:
                json.dump(self.downloads, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving download DB: {e}")
    
    def is_duplicate_url(self, url: str) -> bool:
        """Check if URL was already downloaded"""
        return url in self.downloads.get("urls", {})
    
    def is_duplicate_hash(self, file_hash: str) -> bool:
        """Check if file hash already exists"""
        return file_hash in self.downloads.get("files", {})
    
    def add_download(self, url: str, file_path: Path, file_hash: str, category: str):
        """Record a successful download"""
        if "files" not in self.downloads:
            self.downloads["files"] = {}
        if "urls" not in self.downloads:
            self.downloads["urls"] = {}
        
        self.downloads["files"][file_hash] = {
            "path": str(file_path),
            "url": url,
            "category": category,
            "timestamp": time.time()
        }
        
        self.downloads["urls"][url] = {
            "hash": file_hash,
            "path": str(file_path),
            "timestamp": time.time()
        }
        
        self._save_db()
    
    def get_stats(self) -> Dict:
        """Get download statistics"""
        return {
            "total_files": len(self.downloads.get("files", {})),
            "total_urls": len(self.downloads.get("urls", {}))
        }


class DocumentDownloader:
    """
    Robust PDF downloader with validation and duplicate detection
    """
    
    def __init__(self, temp_dir: Path = DATA_DIR / "temp"):
        self.temp_dir = temp_dir
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.tracker = DownloadTracker()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """Calculate hash of file for duplicate detection"""
        hash_obj = hashlib.new(HASH_ALGORITHM)
        
        with open(file_path, 'rb') as f:
            # Read in chunks for memory efficiency
            for chunk in iter(lambda: f.read(4096), b''):
                hash_obj.update(chunk)
        
        return hash_obj.hexdigest()
    
    def extract_filename_from_url(self, url: str, response: requests.Response = None) -> str:
        """Extract filename from URL or Content-Disposition header"""
        # Try Content-Disposition header first
        if response and 'Content-Disposition' in response.headers:
            content_disp = response.headers['Content-Disposition']
            if 'filename=' in content_disp:
                filename = content_disp.split('filename=')[-1].strip('"\'')
                return unquote(filename)
        
        # Fall back to URL path
        parsed = urlparse(url)
        filename = Path(unquote(parsed.path)).name
        
        # If no extension or not PDF, add .pdf
        if not filename or not filename.lower().endswith('.pdf'):
            filename = f"document_{hash(url)[:8]}.pdf"
        
        return filename
    
    def validate_pdf(self, file_path: Path) -> bool:
        """Validate that file is a proper PDF"""
        try:
            # Check size
            size_kb = file_path.stat().st_size / 1024
            if size_kb < MIN_FILE_SIZE_KB:
                logger.warning(f"File too small: {size_kb:.1f} KB")
                return False
            
            if size_kb > MAX_FILE_SIZE_MB * 1024:
                logger.warning(f"File too large: {size_kb:.1f} KB")
                return False
            
            # Check PDF header
            with open(file_path, 'rb') as f:
                header = f.read(5)
                if header != b'%PDF-':
                    logger.warning("Invalid PDF header")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating PDF: {e}")
            return False
    
    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def _download_with_retry(self, url: str) -> requests.Response:
        """Download with retry logic"""
        response = self.session.get(
            url,
            timeout=DOWNLOAD_TIMEOUT,
            stream=True,
            allow_redirects=True
        )
        response.raise_for_status()
        return response
    
    def download_pdf(self, url: str, force: bool = False) -> Optional[Path]:
        """
        Download PDF from URL
        
        Args:
            url: URL to download from
            force: Force download even if duplicate
            
        Returns:
            Path to downloaded file or None if failed
        """
        try:
            # Check if already downloaded
            if not force and self.tracker.is_duplicate_url(url):
                logger.info(f"Skipping duplicate URL: {url}")
                return None
            
            logger.info(f"Downloading: {url}")
            
            # Download file
            response = self._download_with_retry(url)
            
            # Check Content-Type
            content_type = response.headers.get('Content-Type', '').lower()
            if 'pdf' not in content_type and 'octet-stream' not in content_type:
                logger.warning(f"Not a PDF (Content-Type: {content_type})")
                return None
            
            # Get filename
            filename = self.extract_filename_from_url(url, response)
            temp_path = self.temp_dir / filename
            
            # Download with progress bar
            total_size = int(response.headers.get('content-length', 0))
            
            with open(temp_path, 'wb') as f:
                if total_size > 0:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=filename) as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                else:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
            
            # Validate PDF
            if not self.validate_pdf(temp_path):
                logger.warning(f"Invalid PDF, deleting: {filename}")
                temp_path.unlink()
                return None
            
            # Check for duplicate content
            file_hash = self.calculate_file_hash(temp_path)
            if not force and self.tracker.is_duplicate_hash(file_hash):
                logger.info(f"Duplicate file (hash match): {filename}")
                temp_path.unlink()
                return None
            
            # Add small delay to be respectful
            time.sleep(DELAY_BETWEEN_DOWNLOADS)
            
            logger.info(f"✓ Downloaded: {filename} ({temp_path.stat().st_size / 1024:.1f} KB)")
            return temp_path
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Download failed for {url}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error downloading {url}: {str(e)}")
            return None
    
    def mark_as_downloaded(self, url: str, file_path: Path, category: str):
        """Mark file as successfully downloaded and categorized"""
        file_hash = self.calculate_file_hash(file_path)
        self.tracker.add_download(url, file_path, file_hash, category)
    
    def get_stats(self) -> Dict:
        """Get download statistics"""
        stats = self.tracker.get_stats()
        
        # Calculate total size
        total_size = 0
        for category_dir in DATA_DIR.glob("*/"):
            if category_dir.is_dir() and category_dir.name != "temp":
                for pdf_file in category_dir.glob("*.pdf"):
                    total_size += pdf_file.stat().st_size
        
        stats["total_size_mb"] = total_size / (1024 * 1024)
        stats["total_size_gb"] = total_size / (1024 * 1024 * 1024)
        
        return stats
    
    def cleanup_temp(self):
        """Clean up temporary directory"""
        try:
            for file in self.temp_dir.glob("*"):
                file.unlink()
            logger.info("Cleaned up temporary files")
        except Exception as e:
            logger.error(f"Error cleaning temp directory: {e}")


if __name__ == "__main__":
    # Test downloader
    import sys
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    if len(sys.argv) > 1:
        test_url = sys.argv[1]
        downloader = DocumentDownloader()
        result = downloader.download_pdf(test_url)
        
        if result:
            print(f"\n✓ Download successful: {result}")
            print(f"Size: {result.stat().st_size / 1024:.1f} KB")
        else:
            print("\n✗ Download failed")
    else:
        print("Usage: python downloader.py <pdf_url>")