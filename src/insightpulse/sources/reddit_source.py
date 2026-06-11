"""
Reddit 数据源

通过 Reddit API 搜索讨论帖。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_json, rate_limit_wait


class RedditSource(BaseSource):
    """Reddit 数据源"""

    name = "reddit"
    display_name = "Reddit"
    description = "全球最大的论坛社区，英文讨论"
    language = "en"
    category = "international"

    SEARCH_URL = "https://www.reddit.com/search.json"
    SUBREDDIT_URL = "https://www.reddit.com/r/{subreddit}/search.json"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索Reddit内容"""
        start_time = time.time()
        items = []

        params = {
            "q": keyword,
            "sort": "relevance",
            "limit": min(limit, 100),
            "t": f"{days}d" if days <= 30 else "all",
            "type": "link",
        }

        url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        headers = {
            "User-Agent": "InsightPulse/1.0 (by /u/insightpulse)",
        }

        data = fetch_json(url, headers=headers, timeout=self.timeout)
        if data:
            children = data.get("data", {}).get("children", [])
            for child in children:
                try:
                    item = self._parse_post(child.get("data", {}))
                    if item:
                        items.append(item)
                except Exception:
                    continue

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": data.get("data", {}).get("dist", 0) if data else 0,
            "search_time": round(search_time, 3),
        }

    def _parse_post(self, post: dict) -> Optional[dict]:
        """解析Reddit帖子"""
        title = post.get("title", "")
        if not title:
            return None

        permalink = post.get("permalink", "")
        url = f"https://www.reddit.com{permalink}" if permalink else ""

        # 作者
        author = post.get("author", "")

        # 内容
        selftext = post.get("selftext", "") or ""
        summary = selftext[:300] if selftext else title

        # 互动数据
        engagement = {
            "upvotes": post.get("ups", 0),
            "downvotes": post.get("downs", 0),
            "comments": post.get("num_comments", 0),
            "score": post.get("score", 0),
        }

        # 子版块
        subreddit = post.get("subreddit", "")
        tags = [subreddit] if subreddit else []

        # 时间
        created_utc = post.get("created_utc", 0)
        published_at = None
        if created_utc:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(created_utc))

        # NSFW 过滤
        if post.get("over_18", False):
            return None

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": selftext[:2000],
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": "post",
            "language": "en",
        }
