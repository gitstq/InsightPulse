"""
Hacker News 数据源

通过 HN Algolia API 搜索技术讨论。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_json, rate_limit_wait


class HackerNewsSource(BaseSource):
    """Hacker News 数据源"""

    name = "hackernews"
    display_name = "Hacker News"
    description = "全球顶级技术社区，创业和技术讨论"
    language = "en"
    category = "developer"

    SEARCH_URL = "https://hn.algolia.com/api/v1/search"
    SEARCH_BY_DATE_URL = "https://hn.algolia.com/api/v1/search_by_date"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索HN内容"""
        start_time = time.time()
        items = []

        # 按相关性搜索
        params = {
            "query": keyword,
            "tags": "story",
            "hitsPerPage": min(limit, 50),
            "numericFilters": f"created_at_i>{int(time.time()) - days * 86400}",
        }

        url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        data = fetch_json(url, timeout=self.timeout)
        if data:
            for hit in data.get("hits", []):
                try:
                    item = self._parse_hit(hit)
                    if item:
                        items.append(item)
                except Exception:
                    continue

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": data.get("nbHits", 0) if data else 0,
            "search_time": round(search_time, 3),
        }

    def _parse_hit(self, hit: dict) -> Optional[dict]:
        """解析HN搜索结果"""
        title = hit.get("title", "") or hit.get("story_title", "")
        if not title:
            return None

        # URL
        url = hit.get("url", "") or ""
        if not url:
            object_id = hit.get("objectID", "")
            if object_id:
                url = f"https://news.ycombinator.com/item?id={object_id}"

        # 作者
        author = hit.get("author", "") or ""

        # 内容
        content = hit.get("story_text", "") or hit.get("comment_text", "") or ""
        summary = content[:300] if content else title

        # 互动数据
        engagement = {
            "points": hit.get("points", 0),
            "comments": hit.get("num_comments", 0),
        }

        # 标签
        tags = hit.get("_tags", [])
        tags = [t for t in tags if t not in ("story", "comment", "author_", f"author_{author}")]

        # 时间
        created_ts = hit.get("created_at_i", 0)
        published_at = None
        if created_ts:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(created_ts))

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": content[:2000],
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": "post",
            "language": "en",
        }
