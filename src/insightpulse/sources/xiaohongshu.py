"""
小红书数据源

通过小红书搜索获取笔记内容。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_url, fetch_json, clean_html, parse_relative_time, rate_limit_wait


class XiaohongshuSource(BaseSource):
    """小红书数据源"""

    name = "xiaohongshu"
    display_name = "小红书"
    description = "中国领先的生活方式分享平台，UGC内容丰富"
    language = "zh"
    category = "chinese_social"

    SEARCH_URL = "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes"
    NOTE_URL = "https://www.xiaohongshu.com/explore/"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索小红书笔记"""
        start_time = time.time()
        items = []
        page = 1

        while len(items) < limit:
            payload = json.dumps({
                "keyword": keyword,
                "page": page,
                "page_size": min(20, limit),
                "search_id": "",
                "sort": "general",
                "note_type": 0,
            }).encode()

            headers = {
                "Content-Type": "application/json",
                "Referer": "https://www.xiaohongshu.com/search_result",
                "Origin": "https://www.xiaohongshu.com",
            }

            data = fetch_json(
                self.SEARCH_URL,
                headers=headers,
                timeout=self.timeout,
            )
            if not data:
                break

            items_data = data.get("data", {}).get("items", [])
            if not items_data:
                break

            for item_data in items_data:
                try:
                    note = item_data.get("note_card", {})
                    item = self._parse_note(note)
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

    def _parse_note(self, note: dict) -> Optional[dict]:
        """解析小红书笔记"""
        note_id = note.get("note_id", "")
        if not note_id:
            return None

        title = note.get("display_title", "") or note.get("title", "")
        if not title:
            return None

        url = f"https://www.xiaohongshu.com/explore/{note_id}"

        # 作者
        user = note.get("user", {})
        author = user.get("nickname", "") if user else ""

        # 描述
        desc = note.get("desc", "")
        summary = desc[:300] if desc else title

        # 互动数据
        interact = note.get("interact_info", {})
        engagement = {
            "likes": interact.get("liked_count", "0"),
            "favorites": interact.get("collected_count", "0"),
            "comments": interact.get("comment_count", "0"),
            "shares": interact.get("share_count", "0"),
        }

        # 标签
        tag_list = note.get("tag_list", [])
        tags = [t.get("name", "") for t in tag_list if t.get("name")]

        # 类型
        note_type = note.get("type", "")
        content_type = "video" if note_type == "video" else "post"

        # 时间
        time_val = note.get("time", 0)
        published_at = None
        if time_val:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time_val / 1000))

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": desc[:2000] if desc else "",
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": content_type,
            "language": "zh",
        }
