"""
V2EX 数据源

通过 V2EX API 搜索技术讨论。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_json, parse_relative_time, rate_limit_wait


class V2EXSource(BaseSource):
    """V2EX 数据源"""

    name = "v2ex"
    display_name = "V2EX"
    description = "中国最大的创意工作者社区，技术讨论"
    language = "zh"
    category = "developer"

    SEARCH_URL = "https://www.v2ex.com/api/search"
    HOT_URL = "https://www.v2ex.com/api/topics/hot.json"
    LATEST_URL = "https://www.v2ex.com/api/topics/latest.json"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索V2EX话题"""
        start_time = time.time()
        items = []

        # V2EX API 搜索
        params = f"q={keyword}&limit={min(limit, 50)}"
        url = f"{self.SEARCH_URL}?{params}"
        headers = {"User-Agent": "InsightPulse/1.0"}

        data = fetch_json(url, headers=headers, timeout=self.timeout)
        if data and isinstance(data, list):
            for topic in data:
                try:
                    item = self._parse_topic(topic)
                    if item:
                        items.append(item)
                except Exception:
                    continue

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _parse_topic(self, topic: dict) -> Optional[dict]:
        """解析V2EX话题"""
        title = topic.get("title", "")
        if not title:
            return None

        topic_id = topic.get("id", "")
        url = f"https://www.v2ex.com/t/{topic_id}"

        # 作者
        member = topic.get("member", {})
        author = member.get("username", "") if member else ""

        # 内容
        content = topic.get("content", "") or topic.get("content_rendered", "")
        # 清理HTML
        content = re.sub(r"<[^>]+>", "", content).strip()
        summary = content[:300]

        # 互动数据
        engagement = {
            "replies": topic.get("replies_count", 0),
            "views": topic.get("views", 0) or 0,
        }

        # 标签
        node = topic.get("node", {})
        tags = [node.get("name", "")] if node and node.get("name") else []

        # 时间
        created = topic.get("created", 0)
        published_at = None
        if created:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(created))

        # 最后回复时间
        last_modified = topic.get("last_modified", 0)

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
            "language": "zh",
        }
