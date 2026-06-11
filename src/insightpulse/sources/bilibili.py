"""
B站数据源

通过B站搜索API获取视频内容。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_json, parse_relative_time, rate_limit_wait


class BilibiliSource(BaseSource):
    """B站数据源"""

    name = "bilibili"
    display_name = "B站"
    description = "中国最大的弹幕视频网站，年轻用户群体"
    language = "zh"
    category = "chinese_video"

    SEARCH_URL = "https://api.bilibili.com/x/web-interface/search/type"
    VIDEO_INFO_URL = "https://api.bilibili.com/x/web-interface/view"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索B站视频"""
        start_time = time.time()
        items = []
        page = 1
        page_size = min(20, limit)

        while len(items) < limit:
            params = {
                "search_type": "video",
                "keyword": keyword,
                "page": page,
                "page_size": page_size,
                "order": "totalrank",  # 综合排序
            }

            url = f"{self.SEARCH_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
            headers = {
                "Referer": "https://search.bilibili.com",
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
                ),
            }

            data = fetch_json(url, headers=headers, timeout=self.timeout)
            if not data:
                break

            result = data.get("data", {})
            if not result:
                break

            raw_items = result.get("result", [])
            if not raw_items:
                break

            for raw in raw_items:
                try:
                    item = self._parse_video(raw)
                    if item:
                        items.append(item)
                except Exception:
                    continue

            page += 1
            rate_limit_wait(self.rate_limit)

            num_results = result.get("numResults", 0)
            if page * page_size >= num_results or page > 5:
                break

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _parse_video(self, raw: dict) -> Optional[dict]:
        """解析视频搜索结果"""
        bvid = raw.get("bvid", "") or raw.get("arcurl", "").split("/video/")[-1].split("?")[0] if raw.get("arcurl") else ""
        aid = raw.get("aid", "")

        title = raw.get("title", "")
        # 清理HTML标签
        title = re.sub(r"<[^>]+>", "", title).strip()

        if not title:
            return None

        url = f"https://www.bilibili.com/video/{bvid}" if bvid else ""
        if not url and aid:
            url = f"https://www.bilibili.com/video/av{aid}"

        # 作者
        author = raw.get("author", "") or raw.get("author_name", "")

        # 描述
        description = raw.get("description", "")
        summary = description[:300] if description else title

        # 互动数据
        play_count = self._parse_count(raw.get("play", "0"))
        engagement = {
            "views": play_count,
            "danmaku": raw.get("video_review", 0),
            "likes": self._parse_count(raw.get("favorites", "0")),
            "comments": self._parse_count(raw.get("review", "0")),
        }

        # 标签
        tags = raw.get("tag", "").split(",") if raw.get("tag") else []
        tags = [t.strip() for t in tags if t.strip()]

        # 时长
        duration = raw.get("duration", "")
        video_review = raw.get("video_review", 0)

        # 发布时间
        pub_date = raw.get("pubdate", 0) or raw.get("senddate", 0)
        published_at = None
        if pub_date:
            published_at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(pub_date))

        return {
            "title": title,
            "url": url,
            "source": self.name,
            "author": author,
            "content": description[:2000] if description else "",
            "summary": summary,
            "published_at": published_at,
            "engagement": engagement,
            "tags": tags,
            "content_type": "video",
            "language": "zh",
            "extra": {
                "duration": duration,
                "bvid": bvid,
                "aid": aid,
            },
        }

    @staticmethod
    def _parse_count(value) -> int:
        """解析B站的数量字符串（如"1.2万"）"""
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            value = value.strip()
            if value.endswith("万"):
                return int(float(value[:-1]) * 10000)
            elif value.endswith("亿"):
                return int(float(value[:-1]) * 100000000)
            try:
                return int(value)
            except ValueError:
                return 0
        return 0
