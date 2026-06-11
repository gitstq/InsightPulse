"""
知乎数据源

通过知乎搜索API获取问题和回答。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_url, fetch_json, extract_text, clean_html, parse_relative_time, rate_limit_wait


class ZhihuSource(BaseSource):
    """知乎数据源"""

    name = "zhihu"
    display_name = "知乎"
    description = "中国最大的知识问答社区，高质量长文内容"
    language = "zh"
    category = "chinese_knowledge"

    SEARCH_URL = "https://www.zhihu.com/api/v4/search_v3"
    QUESTION_URL = "https://www.zhihu.com/api/v4/questions/{id}"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索知乎内容"""
        start_time = time.time()
        items = []
        offset = 0
        page_size = min(20, limit)

        while len(items) < limit:
            params = {
                "t": "general",
                "q": keyword,
                "correction": 1,
                "offset": offset,
                "limit": page_size,
                "filter_fields": "",
                "lc_idx": 0,
                "show_all_topics": 0,
                "search_source": "Normal",
            }

            url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
            headers = {
                "Referer": "https://www.zhihu.com/search",
                "X-Requested-With": "XMLHttpRequest",
            }

            data = fetch_json(url, headers=headers, timeout=self.timeout)
            if not data:
                break

            raw_items = data.get("data", [])
            if not raw_items:
                break

            for raw in raw_items:
                try:
                    item = self._parse_item(raw)
                    if item:
                        items.append(item)
                except Exception:
                    continue

            offset += page_size
            rate_limit_wait(self.rate_limit)

            # 检查是否还有更多
            paging = data.get("paging", {})
            if paging.get("is_end", True):
                break

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _parse_item(self, raw: dict) -> Optional[dict]:
        """解析单条搜索结果"""
        obj = raw.get("object", {})
        item_type = raw.get("type", "")
        highlight = raw.get("highlight", "")

        title = obj.get("title", "") or obj.get("name", "")
        url = obj.get("url", "")
        author = ""
        content = ""
        summary = ""
        engagement = {}
        tags = []

        if item_type == "search_result":
            # 搜索结果类型
            title = obj.get("title", "")
            url = obj.get("url", "")
            excerpt = obj.get("excerpt", "") or highlight
            summary = excerpt[:300] if excerpt else ""
            content = excerpt

            # 提取作者
            author_obj = obj.get("author", {})
            author = author_obj.get("name", "") if author_obj else ""

            # 提取互动数据
            engagement = {
                "upvotes": obj.get("voteup_count", 0),
                "comments": obj.get("comment_count", 0),
            }

        elif item_type == "answer":
            title = obj.get("question", {}).get("title", "")
            question_id = obj.get("question", {}).get("id", "")
            url = f"https://www.zhihu.com/question/{question_id}/answer/{obj.get('id', '')}"
            content = clean_html(obj.get("content", "") or obj.get("excerpt", ""))
            summary = content[:300]

            author_obj = obj.get("author", {})
            author = author_obj.get("name", "") if author_obj else ""

            engagement = {
                "upvotes": obj.get("voteup_count", 0),
                "comments": obj.get("comment_count", 0),
            }

        elif item_type == "article":
            title = obj.get("title", "")
            url = obj.get("url", "")
            content = clean_html(obj.get("content", "") or obj.get("excerpt", ""))
            summary = content[:300]

            author_obj = obj.get("author", {})
            author = author_obj.get("name", "") if author_obj else ""

            engagement = {
                "upvotes": obj.get("voteup_count", 0),
                "comments": obj.get("comment_count", 0),
            }

        elif item_type == "question":
            title = obj.get("title", "")
            question_id = obj.get("id", "")
            url = f"https://www.zhihu.com/question/{question_id}"
            summary = obj.get("excerpt", "") or highlight
            content = summary

            engagement = {
                "answers": obj.get("answer_count", 0),
                "followers": obj.get("follower_count", 0),
            }

            # 提取标签
            tags = [t.get("name", "") for t in obj.get("topics", []) if t.get("name")]

        if not title and not content:
            return None

        # 解析时间
        created = obj.get("created_time", 0) or obj.get("created", 0)
        updated = obj.get("updated_time", 0) or obj.get("updated", 0)
        published_at = None
        if updated:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(updated))
        elif created:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(created))

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": content[:2000] if content else "",
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": item_type,
            "language": "zh",
        }
