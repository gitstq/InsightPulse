"""
豆瓣数据源

通过豆瓣搜索获取书影音评价和讨论。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_url, fetch_json, clean_html, parse_relative_time, rate_limit_wait


class DoubanSource(BaseSource):
    """豆瓣数据源"""

    name = "douban"
    display_name = "豆瓣"
    description = "中国领先的书影音评价和社区讨论平台"
    language = "zh"
    category = "chinese_knowledge"

    SEARCH_URL = "https://www.douban.com/j/search_suggest"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索豆瓣内容"""
        start_time = time.time()
        items = []

        # 搜索多个类别
        categories = [
            ("subject", "综合"),
            ("discussion", "讨论"),
        ]

        for cat_type, cat_name in categories:
            cat_items = self._search_category(keyword, cat_type, min(limit, 25))
            items.extend(cat_items)
            rate_limit_wait(self.rate_limit)

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _search_category(self, keyword: str, cat_type: str, limit: int) -> list:
        """搜索特定类别"""
        items = []
        params = {
            "q": keyword,
            "cat": cat_type,
            "start": 0,
        }

        url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        headers = {
            "Referer": "https://www.douban.com/search",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
            ),
        }

        data = fetch_json(url, headers=headers, timeout=self.timeout)
        if not data:
            return items

        raw_items = data.get("cards", [])
        for card in raw_items:
            try:
                item = self._parse_card(card, cat_type)
                if item:
                    items.append(item)
            except Exception:
                continue

        return items[:limit]

    def _parse_card(self, card: dict, cat_type: str) -> Optional[dict]:
        """解析搜索结果卡片"""
        title = card.get("title", "") or card.get("name", "")
        if not title:
            return None

        url = card.get("url", "")
        if not url:
            return None

        # 描述
        desc = card.get("description", "") or card.get("abstract", "") or card.get("text", "")
        summary = desc[:300] if desc else title

        # 作者
        author = card.get("author", "") or card.get("user_name", "")

        # 评分
        rating = card.get("rating", "") or card.get("score", "")

        # 互动数据
        engagement = {}
        if rating:
            try:
                engagement["rating"] = float(rating)
            except ValueError:
                pass
        comments_count = card.get("comments_count", 0) or card.get("total_comments", 0)
        if comments_count:
            engagement["comments"] = comments_count

        # 类型
        card_type = card.get("type", "") or card.get("card_type", "")
        content_type = "review" if "review" in card_type else "post"

        # 标签
        tags = card.get("tags", [])
        if isinstance(tags, str):
            tags = [t.strip() for t in tags.split(",") if t.strip()]

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": desc[:2000] if desc else "",
            "summary": summary,
            "published_at": None,
            "engagement": engagement,
            "tags": tags,
            "content_type": content_type,
            "language": "zh",
        }
