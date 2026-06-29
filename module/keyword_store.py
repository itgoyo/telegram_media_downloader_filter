"""SQLite backed keyword filter storage."""

import os
import sqlite3
import time
from typing import Iterable, List, Optional, Tuple


class KeywordStore:
    """Store and match forwarding skip keywords."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._initialized = False
        self._keyword_cache: Optional[List[str]] = None

    def _ensure_table(self):
        if self._initialized:
            return

        db_dir = os.path.dirname(self.db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS skip_keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT NOT NULL,
                    normalized_keyword TEXT NOT NULL UNIQUE,
                    created_at INTEGER NOT NULL
                )
                """
            )
            conn.commit()

        self._initialized = True

    @staticmethod
    def normalize_keyword(keyword: str) -> str:
        """Normalize keyword for case-insensitive matching and uniqueness."""
        return keyword.strip().casefold()

    def add_keywords(self, keywords: Iterable[str]) -> Tuple[List[str], List[str]]:
        """Add keywords and return (added, existed)."""
        self._ensure_table()
        added: List[str] = []
        existed: List[str] = []
        now = int(time.time())

        with sqlite3.connect(self.db_path) as conn:
            for keyword in keywords:
                keyword = keyword.strip()
                normalized_keyword = self.normalize_keyword(keyword)
                if not normalized_keyword:
                    continue
                try:
                    conn.execute(
                        """
                        INSERT INTO skip_keywords
                            (keyword, normalized_keyword, created_at)
                        VALUES (?, ?, ?)
                        """,
                        (keyword, normalized_keyword, now),
                    )
                    added.append(keyword)
                except sqlite3.IntegrityError:
                    existed.append(keyword)
            conn.commit()

        if added:
            self._keyword_cache = None

        return added, existed

    def remove_keywords(self, keywords: Iterable[str]) -> Tuple[List[str], List[str]]:
        """Remove keywords and return (removed, missing)."""
        self._ensure_table()
        removed: List[str] = []
        missing: List[str] = []

        with sqlite3.connect(self.db_path) as conn:
            for keyword in keywords:
                keyword = keyword.strip()
                normalized_keyword = self.normalize_keyword(keyword)
                if not normalized_keyword:
                    continue
                cursor = conn.execute(
                    "DELETE FROM skip_keywords WHERE normalized_keyword = ?",
                    (normalized_keyword,),
                )
                if cursor.rowcount:
                    removed.append(keyword)
                else:
                    missing.append(keyword)
            conn.commit()

        if removed:
            self._keyword_cache = None

        return removed, missing

    def remove_all(self) -> int:
        """Remove all keywords and return the removed count."""
        self._ensure_table()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM skip_keywords")
            conn.commit()
            removed_count = cursor.rowcount

        if removed_count:
            self._keyword_cache = None

        return removed_count

    def list_keywords(self) -> List[str]:
        """List stored keywords."""
        if self._keyword_cache is not None:
            return list(self._keyword_cache)

        self._ensure_table()
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT keyword FROM skip_keywords ORDER BY id"
            ).fetchall()
        self._keyword_cache = [row[0] for row in rows]
        return list(self._keyword_cache)

    def match_text(self, text: Optional[str]) -> Optional[str]:
        """Return the first keyword contained in text, otherwise None."""
        if not text:
            return None

        normalized_text = text.casefold()
        for keyword in self.list_keywords():
            if self.normalize_keyword(keyword) in normalized_text:
                return keyword

        return None
