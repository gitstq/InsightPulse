"""
数据库管理模块

使用 SQLite 持久化存储搜索历史和趋势数据。
"""

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from .config import Config


class Database:
    """SQLite 数据库管理器"""

    def __init__(self, config: Config):
        self.config = config
        self.db_path = Path(config.db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """初始化数据库表"""
        conn = self._get_conn()
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS searches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    total_items INTEGER DEFAULT 0,
                    sources TEXT DEFAULT '[]',
                    top_keywords TEXT DEFAULT '[]',
                    sentiment_summary TEXT DEFAULT '{}',
                    duration REAL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    search_id INTEGER,
                    title TEXT,
                    url TEXT UNIQUE,
                    source TEXT,
                    author TEXT,
                    content TEXT,
                    summary TEXT,
                    published_at TEXT,
                    engagement TEXT DEFAULT '{}',
                    tags TEXT DEFAULT '[]',
                    sentiment TEXT DEFAULT 'neutral',
                    relevance_score REAL DEFAULT 0,
                    keywords TEXT DEFAULT '[]',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (search_id) REFERENCES searches(id)
                );

                CREATE INDEX IF NOT EXISTS idx_searches_keyword ON searches(keyword);
                CREATE INDEX IF NOT EXISTS idx_searches_timestamp ON searches(timestamp);
                CREATE INDEX IF NOT EXISTS idx_items_source ON items(source);
                CREATE INDEX IF NOT EXISTS idx_items_url ON items(url);
                CREATE INDEX IF NOT EXISTS idx_items_search_id ON items(search_id);

                CREATE TABLE IF NOT EXISTS trends (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    value INTEGER DEFAULT 0,
                    source TEXT DEFAULT 'all',
                    UNIQUE(keyword, timestamp, source)
                );

                CREATE INDEX IF NOT EXISTS idx_trends_keyword ON trends(keyword);
                CREATE INDEX IF NOT EXISTS idx_trends_timestamp ON trends(timestamp);
            """)
            conn.commit()
        finally:
            conn.close()

    def save_search(self, keyword: str, items: list, sources_used: list, duration: float = 0):
        """保存搜索结果"""
        conn = self._get_conn()
        try:
            timestamp = datetime.now().isoformat()

            # 保存搜索记录
            cursor = conn.execute(
                "INSERT INTO searches (keyword, timestamp, total_items, sources, duration) VALUES (?, ?, ?, ?, ?)",
                (keyword, timestamp, len(items), json.dumps(sources_used), duration),
            )
            search_id = cursor.lastrowid

            # 保存内容项
            for item in items:
                try:
                    conn.execute(
                        """INSERT OR IGNORE INTO items
                        (search_id, title, url, source, author, content, summary, published_at, engagement, tags, sentiment, relevance_score, keywords)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            search_id, item.title, item.url, item.source, item.author,
                            (item.content or "")[:2000], item.summary, item.published_at,
                            json.dumps(item.engagement), json.dumps(item.tags),
                            item.sentiment, item.relevance_score, json.dumps(item.keywords),
                        ),
                    )
                except Exception:
                    continue

            # 保存趋势数据
            conn.execute(
                """INSERT OR REPLACE INTO trends (keyword, timestamp, value, source) VALUES (?, ?, ?, ?)""",
                (keyword, timestamp, len(items), "all"),
            )

            conn.commit()
        finally:
            conn.close()

    def get_search_history(self, keyword: str, days: int = 30) -> list:
        """获取搜索历史"""
        conn = self._get_conn()
        try:
            since = (datetime.now() - timedelta(days=days)).isoformat()
            rows = conn.execute(
                """SELECT timestamp, total_items as item_count, sources, duration
                FROM searches WHERE keyword = ? AND timestamp >= ? ORDER BY timestamp""",
                (keyword, since),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_trend_data(self, keyword: str, days: int = 30) -> list:
        """获取趋势数据"""
        conn = self._get_conn()
        try:
            since = (datetime.now() - timedelta(days=days)).isoformat()
            rows = conn.execute(
                """SELECT timestamp, value, source FROM trends
                WHERE keyword = ? AND timestamp >= ? ORDER BY timestamp""",
                (keyword, since),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_recent_searches(self, limit: int = 20) -> list:
        """获取最近的搜索记录"""
        conn = self._get_conn()
        try:
            rows = conn.execute(
                """SELECT keyword, timestamp, total_items, sources FROM searches
                ORDER BY timestamp DESC LIMIT ?""",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def get_stats(self) -> dict:
        """获取数据库统计"""
        conn = self._get_conn()
        try:
            total_searches = conn.execute("SELECT COUNT(*) FROM searches").fetchone()[0]
            total_items = conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
            unique_keywords = conn.execute("SELECT COUNT(DISTINCT keyword) FROM searches").fetchone()[0]
            sources = conn.execute("SELECT DISTINCT source FROM items").fetchall()
            return {
                "total_searches": total_searches,
                "total_items": total_items,
                "unique_keywords": unique_keywords,
                "sources": [row[0] for row in sources],
                "db_size_mb": round(self.db_path.stat().st_size / 1024 / 1024, 2),
            }
        finally:
            conn.close()
