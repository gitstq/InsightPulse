"""
数据模型定义

定义 InsightPulse 中使用的所有数据结构。
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Optional


class SourceType(Enum):
    """数据源类型"""
    ZHIHU = "zhihu"
    WEIBO = "weibo"
    BILIBILI = "bilibili"
    XIAOHONGSHU = "xiaohongshu"
    DOUYIN = "douyin"
    WECHAT = "wechat"
    V2EX = "v2ex"
    XUEQIU = "xueqiu"
    DOUBAN = "douban"
    GITHUB = "github"
    HACKERNEWS = "hackernews"
    REDDIT = "reddit"
    YOUTUBE = "youtube"


class SentimentType(Enum):
    """情感类型"""
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"


class ContentType(Enum):
    """内容类型"""
    ARTICLE = "article"
    POST = "post"
    COMMENT = "comment"
    VIDEO = "video"
    REPO = "repo"
    QUESTION = "question"
    ANSWER = "answer"
    TWEET = "tweet"
    REVIEW = "review"
    NEWS = "news"


@dataclass
class SourceResult:
    """单个数据源的搜索结果"""
    source: str
    items: list = field(default_factory=list)
    total_found: int = 0
    search_time: float = 0.0
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "total_found": self.total_found,
            "search_time": round(self.search_time, 3),
            "error": self.error,
            "items": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.items],
        }


@dataclass
class ContentItem:
    """单条内容项"""
    title: str = ""
    url: str = ""
    source: str = ""
    author: str = ""
    content: str = ""
    summary: str = ""
    published_at: Optional[str] = None
    engagement: dict = field(default_factory=dict)
    tags: list = field(default_factory=list)
    content_type: str = "post"
    sentiment: str = "neutral"
    keywords: list = field(default_factory=list)
    relevance_score: float = 0.0
    language: str = "zh"
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "author": self.author,
            "content": self.content[:500] if self.content else "",
            "summary": self.summary,
            "published_at": self.published_at,
            "engagement": self.engagement,
            "tags": self.tags,
            "content_type": self.content_type,
            "sentiment": self.sentiment,
            "keywords": self.keywords,
            "relevance_score": round(self.relevance_score, 3),
            "language": self.language,
        }


@dataclass
class SearchResult:
    """聚合搜索结果"""
    keyword: str = ""
    search_time: str = ""
    total_items: int = 0
    sources_used: list = field(default_factory=list)
    items: list = field(default_factory=list)
    source_details: dict = field(default_factory=dict)
    top_keywords: list = field(default_factory=list)
    sentiment_summary: dict = field(default_factory=dict)
    trend_data: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "keyword": self.keyword,
            "search_time": self.search_time,
            "total_items": self.total_items,
            "sources_used": self.sources_used,
            "items": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.items],
            "source_details": self.source_details,
            "top_keywords": self.top_keywords,
            "sentiment_summary": self.sentiment_summary,
        }

    def to_markdown(self) -> str:
        """转换为 Markdown 格式"""
        lines = [
            f"# InsightPulse 搜索报告: {self.keyword}",
            f"\n> 搜索时间: {self.search_time}  |  结果总数: {self.total_items}  |  数据源: {', '.join(self.sources_used)}",
            "\n---\n",
        ]

        # 按来源分组
        source_groups = {}
        for item in self.items:
            src = item.source
            if src not in source_groups:
                source_groups[src] = []
            source_groups[src].append(item)

        for source, items in source_groups.items():
            lines.append(f"\n## {self._source_label(source)}")
            lines.append(f"\n共 {len(items)} 条结果\n")
            for i, item in enumerate(items, 1):
                lines.append(f"### {i}. {item.title}")
                lines.append(f"- **来源**: {source} | **作者**: {item.author or '未知'}")
                if item.published_at:
                    lines.append(f"- **时间**: {item.published_at}")
                if item.engagement:
                    eng_parts = [f"{k}: {v}" for k, v in item.engagement.items() if v]
                    if eng_parts:
                        lines.append(f"- **互动**: {', '.join(eng_parts)}")
                if item.sentiment and item.sentiment != "neutral":
                    sentiment_label = {"positive": "正面", "negative": "负面", "mixed": "混合"}.get(item.sentiment, item.sentiment)
                    lines.append(f"- **情感**: {sentiment_label}")
                if item.summary:
                    lines.append(f"\n> {item.summary}")
                if item.url:
                    lines.append(f"\n[查看原文]({item.url})")
                lines.append("")

        if self.top_keywords:
            lines.append("\n## 热门关键词")
            lines.append(", ".join(f"`{kw}`" for kw in self.top_keywords))

        if self.sentiment_summary:
            lines.append("\n## 情感分析概览")
            for sentiment, count in self.sentiment_summary.items():
                label = {"positive": "正面", "negative": "负面", "neutral": "中性", "mixed": "混合"}.get(sentiment, sentiment)
                lines.append(f"- {label}: {count}")

        return "\n".join(lines)

    def to_html(self) -> str:
        """转换为 HTML 格式"""
        md = self.to_markdown()
        # 简单的 Markdown 到 HTML 转换
        html = md
        html = html.replace("&", "&amp;")
        html = html.replace("<", "&lt;").replace(">", "&gt;")
        # 标题
        for i in range(6, 0, -1):
            html = html.replace(f"{'#' * i} ", f"<h{i}>").replace(f"\n", f"</h{i}>\n", 1)
        # 加粗
        html = html.replace("**", "<strong>", 1).replace("**", "</strong>", 1)
        # 链接
        import re
        html = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', html)
        # 引用
        html = html.replace("&gt; ", "<blockquote>")
        # 列表
        html = html.replace("- ", "<li>")

        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>InsightPulse - {self.keyword}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; background: #0d1117; color: #c9d1d9; }}
        h1 {{ color: #58a6ff; border-bottom: 1px solid #30363d; padding-bottom: 10px; }}
        h2 {{ color: #79c0ff; margin-top: 30px; }}
        h3 {{ color: #d2a8ff; }}
        a {{ color: #58a6ff; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        blockquote {{ border-left: 3px solid #58a6ff; padding-left: 15px; color: #8b949e; margin: 10px 0; }}
        li {{ margin: 5px 0; }}
        code {{ background: #161b22; padding: 2px 6px; border-radius: 3px; font-size: 0.9em; }}
        hr {{ border: none; border-top: 1px solid #30363d; margin: 20px 0; }}
    </style>
</head>
<body>
{html}
</body>
</html>"""

    @staticmethod
    def _source_label(source: str) -> str:
        """获取数据源中文名称"""
        labels = {
            "zhihu": "知乎", "weibo": "微博", "bilibili": "B站",
            "xiaohongshu": "小红书", "douyin": "抖音", "wechat": "微信",
            "v2ex": "V2EX", "xueqiu": "雪球", "douban": "豆瓣",
            "github": "GitHub", "hackernews": "Hacker News", "reddit": "Reddit",
            "youtube": "YouTube",
        }
        return labels.get(source, source)


@dataclass
class TrendPoint:
    """趋势数据点"""
    timestamp: str = ""
    value: int = 0
    source: str = ""
    label: str = ""

    def to_dict(self) -> dict:
        return {"timestamp": self.timestamp, "value": self.value, "source": self.source, "label": self.label}


@dataclass
class TrendData:
    """趋势数据"""
    keyword: str = ""
    points: list = field(default_factory=list)
    period_days: int = 7
    peak_time: str = ""
    peak_value: int = 0
    avg_value: float = 0.0
    growth_rate: float = 0.0

    def to_dict(self) -> dict:
        return {
            "keyword": self.keyword,
            "period_days": self.period_days,
            "peak_time": self.peak_time,
            "peak_value": self.peak_value,
            "avg_value": round(self.avg_value, 2),
            "growth_rate": round(self.growth_rate, 2),
            "points": [p.to_dict() for p in self.points],
        }
