
import sqlite3
import json
import time
from typing import Optional, Any
from .config import Config

class CacheManager:
    def __init__(self, db_path=None):
        self.db_path = db_path or Config.CACHE_DB_FILE
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database table."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS response_cache (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    expires_at REAL NOT NULL
                )
            """)
            # Index for fast expiry cleanup
            conn.execute("CREATE INDEX IF NOT EXISTS idx_expires_at ON response_cache(expires_at)")
    
    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value if it exists and hasn't expired."""
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT value FROM response_cache WHERE key = ? AND expires_at > ?",
                (key, now)
            )
            row = cursor.fetchone()
            if row:
                try:
                    return json.loads(row[0])
                except json.JSONDecodeError:
                    return None
            return None

    def set(self, key: str, value: Any, ttl_seconds: int = 300):
        """Store a value with a TTL."""
        if value is None:
            return
            
        expires_at = time.time() + ttl_seconds
        json_val = json.dumps(value)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO response_cache (key, value, expires_at) VALUES (?, ?, ?)",
                (key, json_val, expires_at)
            )
    
    def cleanup(self):
        """Remove expired entries."""
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM response_cache WHERE expires_at <= ?", (now,))

    def clear(self):
        """Clear all cache."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM response_cache")
