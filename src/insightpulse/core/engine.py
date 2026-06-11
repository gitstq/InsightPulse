"""
核心搜索引擎

协调所有数据源的搜索、聚合、分析和输出。
"""

import time
import sqlite3
import json
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional

from .config import Config
from .models import SearchResult, ContentItem, TrendData, TrendPoint
from .cache import CacheManager
from .database import Database
from ..sources.registry import SourceRegistry
from ..nlp.analyzer import TextAnalyzer


class InsightEngine:
    """InsightPulse 核心引擎"""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.cache = CacheManager(self.config)
        self.db = Database(self.config)
        self.registry = SourceRegistry(self.config)
        self.analyzer = TextAnalyzer()

    def search(
        self,
        keyword: str,
        days: int = 30,
        sources: Optional[list] = None,
        limit: int = 50,
        use_cache: bool = True,
    ) -> SearchResult:
        """执行跨平台搜索"""
        start_time = time.time()

        # 获取启用的数据源
        available_sources = self.registry.get_available_sources(sources)
        if not available_sources:
            return SearchResult(
                keyword=keyword,
                search_time=datetime.now().isoformat(),
                items=[],
            )

        # 并行搜索所有数据源
        all_items = []
        source_details = {}
        sources_used = []

        with ThreadPoolExecutor(max_workers=self.config.max_concurrent_sources) as executor:
            future_to_source = {}
            for source_name in available_sources:
                source = self.registry.get_source(source_name)
                if source and source.is_available():
                    # 检查缓存
                    if use_cache:
                        cached = self.cache.get(keyword, source_name, days)
                        if cached:
                            source_details[source_name] = cached
                            all_items.extend(cached.get("items", []))
                            sources_used.append(source_name)
                            continue

                    future = executor.submit(
                        self._search_single_source,
                        source, keyword, days, limit
                    )
                    future_to_source[future] = source_name

            for future in as_completed(future_to_source):
                source_name = future_to_source[future]
                try:
                    result = future.result(timeout=self.config.request_timeout + 10)
                    items = result.get("items", [])
                    source_details[source_name] = {
                        "total_found": result.get("total", 0),
                        "search_time": result.get("search_time", 0),
                        "items_count": len(items),
                    }
                    all_items.extend(items)
                    sources_used.append(source_name)

                    # 缓存结果
                    if use_cache:
                        self.cache.set(keyword, source_name, days, result)
                except Exception as e:
                    source_details[source_name] = {
                        "error": str(e),
                        "items_count": 0,
                    }

        # 分析和处理结果
        all_items = self._process_items(all_items, keyword)

        # 按相关度排序
        all_items.sort(key=lambda x: x.relevance_score, reverse=True)

        # 提取关键词和情感分析
        top_keywords = self._extract_top_keywords(all_items)
        sentiment_summary = self._analyze_sentiment_summary(all_items)

        # 保存到数据库
        self.db.save_search(keyword, all_items, sources_used)

        elapsed = time.time() - start_time

        return SearchResult(
            keyword=keyword,
            search_time=datetime.now().isoformat(),
            total_items=len(all_items),
            sources_used=sources_used,
            items=all_items[:limit],
            source_details=source_details,
            top_keywords=top_keywords,
            sentiment_summary=sentiment_summary,
        )

    def _search_single_source(self, source, keyword: str, days: int, limit: int) -> dict:
        """搜索单个数据源"""
        try:
            result = source.search(keyword, days=days, limit=limit)
            return result
        except Exception as e:
            return {"items": [], "total": 0, "search_time": 0, "error": str(e)}

    def _process_items(self, items: list, keyword: str) -> list:
        """处理搜索结果：去重、评分、提取关键词"""
        seen_urls = set()
        processed = []

        for item_data in items:
            if isinstance(item_data, dict):
                item = ContentItem(**item_data)
            elif isinstance(item_data, ContentItem):
                item = item_data
            else:
                continue

            # URL 去重
            if item.url and item.url in seen_urls:
                continue
            if item.url:
                seen_urls.add(item.url)

            # 计算相关度分数
            item.relevance_score = self._calculate_relevance(item, keyword)

            # 提取关键词
            if not item.keywords:
                text = f"{item.title} {item.summary} {item.content}"
                item.keywords = self.analyzer.extract_keywords(text)

            # 情感分析
            if item.sentiment == "neutral" and item.content:
                item.sentiment = self.analyzer.analyze_sentiment(item.content)

            processed.append(item)

        return processed

    def _calculate_relevance(self, item: ContentItem, keyword: str) -> float:
        """计算内容相关度分数"""
        score = 0.0
        keyword_lower = keyword.lower()
        keywords = keyword_lower.split()

        # 标题匹配（权重最高）
        title_lower = item.title.lower()
        for kw in keywords:
            if kw in title_lower:
                score += 3.0
        if keyword_lower in title_lower:
            score += 5.0

        # 摘要匹配
        if item.summary:
            summary_lower = item.summary.lower()
            for kw in keywords:
                if kw in summary_lower:
                    score += 1.5
            if keyword_lower in summary_lower:
                score += 2.0

        # 内容匹配
        if item.content:
            content_lower = item.content.lower()
            for kw in keywords:
                if kw in content_lower:
                    score += 0.5

        # 互动数据加权
        if item.engagement:
            for key in ["likes", "upvotes", "favorites", "stars"]:
                val = item.engagement.get(key, 0)
                if val and val > 0:
                    score += min(val / 1000, 2.0)
            for key in ["comments", "replies"]:
                val = item.engagement.get(key, 0)
                if val and val > 0:
                    score += min(val / 500, 1.5)

        # 时间衰减（越新越高分）
        if item.published_at:
            try:
                pub_date = datetime.fromisoformat(item.published_at.replace("Z", "+00:00"))
                days_old = (datetime.now(pub_date.tzinfo) - pub_date).days
                decay = max(0, 1 - days_old / 60)
                score *= (0.5 + 0.5 * decay)
            except (ValueError, TypeError):
                pass

        return score

    def _extract_top_keywords(self, items: list, top_n: int = 15) -> list:
        """从所有结果中提取热门关键词"""
        keyword_count = {}
        for item in items:
            for kw in item.keywords:
                keyword_count[kw] = keyword_count.get(kw, 0) + 1

        sorted_keywords = sorted(keyword_count.items(), key=lambda x: x[1], reverse=True)
        return [kw for kw, count in sorted_keywords[:top_n]]

    def _analyze_sentiment_summary(self, items: list) -> dict:
        """分析整体情感分布"""
        summary = {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0}
        for item in items:
            sentiment = item.sentiment or "neutral"
            if sentiment in summary:
                summary[sentiment] += 1
        return summary

    def track_trend(self, keyword: str, days: int = 7, interval_hours: int = 24) -> TrendData:
        """追踪关键词趋势"""
        # 从数据库获取历史数据
        history = self.db.get_search_history(keyword, days)

        points = []
        for record in history:
            points.append(TrendPoint(
                timestamp=record.get("timestamp", ""),
                value=record.get("item_count", 0),
                source="all",
                label=record.get("timestamp", "")[:10],
            ))

        # 如果历史数据不足，执行实时搜索
        if len(points) < 2:
            result = self.search(keyword, days=days, limit=100)
            points.append(TrendPoint(
                timestamp=datetime.now().isoformat(),
                value=result.total_items,
                source="all",
                label=datetime.now().strftime("%Y-%m-%d"),
            ))

        # 计算趋势指标
        values = [p.value for p in points]
        peak_value = max(values) if values else 0
        avg_value = sum(values) / len(values) if values else 0

        growth_rate = 0.0
        if len(values) >= 2:
            first, last = values[0], values[-1]
            if first > 0:
                growth_rate = ((last - first) / first) * 100

        peak_point = max(points, key=lambda p: p.value) if points else None

        return TrendData(
            keyword=keyword,
            points=points,
            period_days=days,
            peak_time=peak_point.timestamp if peak_point else "",
            peak_value=peak_value,
            avg_value=avg_value,
            growth_rate=growth_rate,
        )

    def generate_report(self, topic: str, days: int = 30, format: str = "html") -> str:
        """生成完整研究报告"""
        result = self.search(topic, days=days, limit=100)

        if format == "markdown":
            return result.to_markdown()
        elif format == "json":
            return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
        else:
            return result.to_html()
