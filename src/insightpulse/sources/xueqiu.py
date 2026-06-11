"""
雪球数据源

通过雪球搜索获取财经讨论和投资观点。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_url, fetch_json, clean_html, parse_relative_time, rate_limit_wait


class XueqiuSource(BaseSource):
    """雪球数据源"""

    name = "xueqiu"
    display_name = "雪球"
    description = "中国领先的财经社交平台，投资讨论和股票分析"
    language = "zh"
    category = "chinese_finance"

    SEARCH_URL = "https://xueqiu.com/query/v1/search/web.json"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索雪球内容"""
        start_time = time.time()
        items = []
        page = 1

        while len(items) < limit:
            params = {
                "q": keyword,
                "page": page,
                "size": min(20, limit),
            }

            url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
            headers = {
                "Referer": "https://xueqiu.com/search",
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
                ),
            }

            data = fetch_json(url, headers=headers, timeout=self.timeout)
            if not data:
                break

            raw_items = data.get("list", [])
            if not raw_items:
                break

            for raw in raw_items:
                try:
                    item = self._parse_item(raw)
                    if item:
                        items.append(item)
                except Exception:
                    continue

            page += 1
            rate_limit_wait(self.rate_limit)

            if page > 5:
                break

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _parse_item(self, raw: dict) -> Optional[dict]:
        """解析雪球搜索结果"""
        title = raw.get("title", "") or raw.get("text", "")[:80]
        if not title:
            return None

        # 清理HTML
        title = re.sub(r"<[^>]+>", "", title).strip()

        url = raw.get("target", "") or raw.get("url", "")
        if not url:
            return None

        # 作者
        user = raw.get("user", {})
        author = user.get("screen_name", "") if user else raw.get("user_name", "")

        # 内容
        description = raw.get("description", "") or raw.get("text", "")
        description = re.sub(r"<[^>]+>", "", description).strip()
        summary = description[:300]

        # 互动数据
        engagement = {
            "retweets": raw.get("retweet_count", 0),
            "replies": raw.get("reply_count", 0),
            "likes": raw.get("like_count", 0),
        }

        # 标签
        tags = raw.get("topic", [])
        if isinstance(tags, str):
            tags = [tags]

        # 时间
        created_at = raw.get("created_at", 0)
        published_at = None
        if created_at:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(created_at / 1000))

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": description[:2000],
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": "post",
            "language": "zh",
        }
