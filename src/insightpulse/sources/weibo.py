"""
微博数据源

通过微博搜索获取热门帖子和讨论。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_url, fetch_json, clean_html, parse_relative_time, rate_limit_wait


class WeiboSource(BaseSource):
    """微博数据源"""

    name = "weibo"
    display_name = "微博"
    description = "中国最大的社交媒体平台，实时热点和讨论"
    language = "zh"
    category = "chinese_social"

    SEARCH_URL = "https://m.weibo.cn/api/container/getIndex"
    HOT_URL = "https://weibo.com/ajax/side/hotSearch"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索微博内容"""
        start_time = time.time()
        items = []
        page = 1

        while len(items) < limit:
            params = {
                "containerid": f"100103type=1&q={keyword}",
                "page_type": "searchall",
                "page": page,
            }

            url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
            headers = {
                "Referer": "https://m.weibo.cn/search",
                "X-Requested-With": "XMLHttpRequest",
                "MWeibo-Pwa": "1",
            }

            data = fetch_json(url, headers=headers, timeout=self.timeout)
            if not data:
                break

            cards = data.get("data", {}).get("cards", [])
            if not cards:
                break

            for card in cards:
                try:
                    card_group = card.get("card_group", [])
                    if card_group:
                        for sub_card in card_group:
                            item = self._parse_card(sub_card)
                            if item:
                                items.append(item)
                    else:
                        item = self._parse_card(card)
                        if item:
                            items.append(item)
                except Exception:
                    continue

            page += 1
            rate_limit_wait(self.rate_limit)

            if page > 5:  # 限制页数
                break

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _parse_card(self, card: dict) -> Optional[dict]:
        """解析微博卡片"""
        mblog = card.get("mblog", {})
        if not mblog:
            return None

        mid = mblog.get("id", "")
        if not mid:
            return None

        title = mblog.get("page_title", "") or mblog.get("raw_text", "")[:80]
        text = mblog.get("text", "") or mblog.get("raw_text", "")
        clean_text = re.sub(r"<[^>]+>", "", text).strip()
        summary = clean_text[:300]

        # 提取作者
        user = mblog.get("user", {})
        author = user.get("screen_name", "") if user else ""

        # 构建URL
        user_id = user.get("id", "") if user else ""
        url = f"https://weibo.com/{user_id}/{mid}" if user_id and mid else ""

        # 互动数据
        engagement = {
            "reposts": mblog.get("reposts_count", 0),
            "comments": mblog.get("comments_count", 0),
            "likes": mblog.get("attitudes_count", 0),
        }

        # 解析时间
        created_at = mblog.get("created_at", "")
        published_at = parse_relative_time(created_at)

        # 提取标签
        tags = re.findall(r"#([^#]+)#", text)

        return {
            "title": title or clean_text[:80],
            "url": url,
            "source": self.name,
            "author": author,
            "content": clean_text[:2000],
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": "post",
            "language": "zh",
        }
