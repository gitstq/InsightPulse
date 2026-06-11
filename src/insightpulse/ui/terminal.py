"""
终端 UI 模块

提供美观的终端输出格式。
"""

import sys
from datetime import datetime


class TerminalUI:
    """终端界面"""

    COLORS = {
        "reset": "\033[0m",
        "bold": "\033[1m",
        "dim": "\033[2m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "bright_red": "\033[91m",
        "bright_green": "\033[92m",
        "bright_yellow": "\033[93m",
        "bright_blue": "\033[94m",
        "bright_magenta": "\033[95m",
        "bright_cyan": "\033[96m",
    }

    SOURCE_ICONS = {
        "zhihu": "📚",
        "weibo": "📢",
        "bilibili": "🎬",
        "xiaohongshu": "📕",
        "douyin": "🎵",
        "wechat": "💬",
        "v2ex": "💻",
        "xueqiu": "📈",
        "douban": "⭐",
        "github": "🐙",
        "hackernews": "🔶",
        "reddit": "🟠",
        "youtube": "▶️",
    }

    SOURCE_LABELS = {
        "zhihu": "知乎", "weibo": "微博", "bilibili": "B站",
        "xiaohongshu": "小红书", "douyin": "抖音", "wechat": "微信",
        "v2ex": "V2EX", "xueqiu": "雪球", "douban": "豆瓣",
        "github": "GitHub", "hackernews": "HN", "reddit": "Reddit",
        "youtube": "YouTube",
    }

    def _color(self, text: str, color: str) -> str:
        """添加颜色"""
        if not sys.stdout.isatty():
            return text
        return f"{self.COLORS.get(color, '')}{text}{self.COLORS['reset']}"

    def _bold(self, text: str) -> str:
        return self._color(text, "bold")

    def _source_icon(self, source: str) -> str:
        return self.SOURCE_ICONS.get(source, "📄")

    def _source_label(self, source: str) -> str:
        return self.SOURCE_LABELS.get(source, source)

    def print_header(self, text: str):
        """打印标题"""
        width = max(len(text) + 4, 60)
        print()
        print(self._color("═" * width, "cyan"))
        print(self._color(f"  {text}", "bold"))
        print(self._color("═" * width, "cyan"))
        print()

    def print_info(self, text: str):
        """打印信息"""
        print(self._color(f"  ℹ {text}", "blue"))

    def print_success(self, text: str):
        """打印成功信息"""
        print(self._color(f"  ✓ {text}", "green"))

    def print_warning(self, text: str):
        """打印警告"""
        print(self._color(f"  ⚠ {text}", "yellow"))

    def print_error(self, text: str):
        """打印错误"""
        print(self._color(f"  ✗ {text}", "red"))

    def print_results(self, results):
        """打印搜索结果"""
        # 概览
        print(self._color(f"  找到 {self._bold(str(results.total_items))} 条结果", "bright_cyan"))
        print(self._color(f"  数据源: {', '.join(results.sources_used)}", "dim"))
        print()

        # 按来源分组
        source_groups = {}
        for item in results.items:
            src = item.source
            if src not in source_groups:
                source_groups[src] = []
            source_groups[src].append(item)

        for source, items in source_groups.items():
            icon = self._source_icon(source)
            label = self._source_label(source)
            print(self._color(f"  {icon} {label} ({len(items)}条)", "bold"))
            print(self._color(f"  {'─' * 50}", "dim"))

            for i, item in enumerate(items[:10], 1):
                # 标题
                title = item.title[:70] + "..." if len(item.title) > 70 else item.title
                print(f"    {self._color(str(i) + '.', 'yellow')} {self._bold(title)}")

                # 元信息
                meta_parts = []
                if item.author:
                    meta_parts.append(f"@{item.author}")
                if item.published_at:
                    date_str = item.published_at[:10]
                    meta_parts.append(date_str)

                # 互动数据
                eng_labels = {
                    "likes": "赞", "upvotes": "赞", "favorites": "藏",
                    "comments": "评", "replies": "复", "views": "阅",
                    "stars": "Star", "forks": "Fork", "points": "分",
                    "reposts": "转", "shares": "分",
                }
                for key, label in eng_labels.items():
                    val = item.engagement.get(key, 0)
                    if val and val > 0:
                        if val >= 10000:
                            val_str = f"{val / 10000:.1f}w"
                        elif val >= 1000:
                            val_str = f"{val / 1000:.1f}k"
                        else:
                            val_str = str(val)
                        meta_parts.append(f"{label}:{val_str}")

                if meta_parts:
                    print(self._color(f"      {' | '.join(meta_parts)}", "dim"))

                # 摘要
                if item.summary:
                    summary = item.summary[:100] + "..." if len(item.summary) > 100 else item.summary
                    print(self._color(f"      {summary}", "dim"))

                # 情感标签
                if item.sentiment and item.sentiment != "neutral":
                    sentiment_labels = {
                        "positive": ("正面", "green"),
                        "negative": ("负面", "red"),
                        "mixed": ("混合", "yellow"),
                    }
                    label, color = sentiment_labels.get(item.sentiment, (item.sentiment, "white"))
                    print(self._color(f"      [{label}]", color))

                # URL
                if item.url:
                    print(self._color(f"      {item.url}", "blue"))
                print()

        # 热门关键词
        if results.top_keywords:
            print(self._color("  🔑 热门关键词:", "bold"))
            kw_str = "  ".join(f"[{kw}]" for kw in results.top_keywords[:15])
            print(self._color(f"    {kw_str}", "yellow"))
            print()

        # 情感概览
        if results.sentiment_summary:
            total = sum(results.sentiment_summary.values())
            if total > 0:
                print(self._color("  📊 情感分析:", "bold"))
                for sentiment, count in results.sentiment_summary.items():
                    if count > 0:
                        pct = count / total * 100
                        bar = "█" * int(pct / 5) + "░" * (20 - int(pct / 5))
                        labels = {"positive": ("正面", "green"), "negative": ("负面", "red"),
                                  "neutral": ("中性", "dim"), "mixed": ("混合", "yellow")}
                        label, color = labels.get(sentiment, (sentiment, "white"))
                        print(f"    {self._color(label, color)} {bar} {pct:.1f}% ({count})")
                print()

    def print_trend(self, trend_data):
        """打印趋势数据"""
        print(self._color(f"  📈 趋势追踪: {trend_data.keyword}", "bold"))
        print(self._color(f"  周期: {trend_data.period_days}天", "dim"))
        print()

        if trend_data.points:
            values = [p.value for p in trend_data.points]
            max_val = max(values) if values else 1

            for point in trend_data.points:
                bar_len = int(point.value / max(max_val, 1) * 40)
                bar = "█" * bar_len
                label = point.label[:10] if point.label else point.timestamp[:10]
                print(f"  {label} {self._color(bar, 'cyan')} {point.value}")

            print()
            print(self._color(f"  峰值: {trend_data.peak_value} ({trend_data.peak_time[:10]})", "green"))
            print(self._color(f"  均值: {trend_data.avg_value:.1f}", "blue"))
            growth_color = "green" if trend_data.growth_rate >= 0 else "red"
            print(self._color(f"  增长率: {trend_data.growth_rate:+.1f}%", growth_color))
        else:
            print(self._color("  暂无趋势数据", "dim"))
