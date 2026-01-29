
import sqlite3
import logging
import json
from pathlib import Path
from typing import Optional, List, Tuple
from datetime import datetime

from crawler.config import DB_PATH

logger = logging.getLogger(__name__)

class CrawlerDB:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize the database schema."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Queue table: URLs to visit
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS queue (
            url TEXT PRIMARY KEY,
            depth INTEGER,
            priority INTEGER DEFAULT 0,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        # Visited table: URLs already processed
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS visited (
            url TEXT PRIMARY KEY,
            status INTEGER,
            content_type TEXT,
            visited_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        # Documents table: Successful downloads
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            url TEXT PRIMARY KEY,
            local_path TEXT,
            category TEXT,
            file_size_bytes INTEGER,
            downloaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        conn.commit()
        conn.close()

    def add_to_queue(self, url: str, depth: int, priority: int = 0):
        """Add a URL to the queue if not visited."""
        if self.is_visited(url):
            return

        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO queue (url, depth, priority) VALUES (?, ?, ?)",
                (url, depth, priority)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB Error adding to queue: {e}")

    def pop_from_queue(self, batch_size: int = 10) -> List[Tuple[str, int]]:
        """Get the next batch of URLs to visit."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Select highest priority, then oldest
            cursor.execute(
                "SELECT url, depth FROM queue ORDER BY priority DESC, added_at ASC LIMIT ?",
                (batch_size,)
            )
            rows = cursor.fetchall()
            
            # Remove from queue immediately to prevent double processing
            # (In a distributed system, we'd use a 'processing' state, but here simple pop is fine)
            if rows:
                urls = [r[0] for r in rows]
                placeholders = ','.join('?' * len(urls))
                cursor.execute(f"DELETE FROM queue WHERE url IN ({placeholders})", urls)
                conn.commit()
            
            conn.close()
            return rows
        except Exception as e:
            logger.error(f"DB Error popping from queue: {e}")
            return []

    def mark_visited(self, url: str, status: int, content_type: str = ""):
        """Mark a URL as visited."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO visited (url, status, content_type) VALUES (?, ?, ?)",
                (url, status, content_type)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB Error marking visited: {e}")

    def is_visited(self, url: str) -> bool:
        """Check if a URL has been visited."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM visited WHERE url = ?", (url,))
            exists = cursor.fetchone()
            conn.close()
            return exists is not None
        except Exception as e:
            logger.error(f"DB Error checking visited: {e}")
            return False
            
    def is_queued(self, url: str) -> bool:
        """Check if a URL is already in the queue."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM queue WHERE url = ?", (url,))
            exists = cursor.fetchone()
            conn.close()
            return exists is not None
        except Exception as e:
             logger.error(f"DB Error checking queue: {e}")
             return False

    def is_document_downloaded(self, url: str) -> bool:
        """Check if a document has already been downloaded."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM documents WHERE url = ?", (url,))
            exists = cursor.fetchone()
            conn.close()
            return exists is not None
        except Exception as e:
            logger.error(f"DB Error checking document: {e}")
            return False

    def log_document(self, url: str, local_path: str, category: str, file_size_bytes: int):
        """Log a successfully downloaded document."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO documents (url, local_path, category, file_size_bytes) VALUES (?, ?, ?, ?)",
                (url, local_path, category, file_size_bytes)
            )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"DB Error logging document: {e}")

    def get_stats(self) -> dict:
        """Get crawler statistics."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            stats = {}
            cursor.execute("SELECT COUNT(*) FROM queue")
            stats['queue_size'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM visited")
            stats['visited_count'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*), SUM(file_size_bytes) FROM documents")
            doc_stats = cursor.fetchone()
            stats['documents_count'] = doc_stats[0]
            stats['total_size_bytes'] = doc_stats[1] or 0
            
            conn.close()
            return stats
        except Exception as e:
            logger.error(f"DB Error getting stats: {e}")
            return {}
