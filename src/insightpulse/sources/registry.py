"""
数据源注册中心

管理所有数据源的注册、发现和调度。
"""

from abc import ABC, abstractmethod
from typing import Optional
from ..core.config import Config


class BaseSource(ABC):
    """数据源基类"""

    name: str = "base"
    display_name: str = "基础数据源"
    description: str = ""
    language: str = "zh"
    category: str = "general"

    def __init__(self, config: Config):
        self.config = config
        source_cfg = config.sources.get(self.name, {})
        if isinstance(source_cfg, dict):
            self.enabled = source_cfg.get("enabled", True)
            self.timeout = source_cfg.get("timeout", 15)
            self.max_results = source_cfg.get("max_results", 50)
            self.rate_limit = source_cfg.get("rate_limit", 1.0)
        else:
            self.enabled = source_cfg.enabled
            self.timeout = source_cfg.timeout
            self.max_results = source_cfg.max_results
            self.rate_limit = source_cfg.rate_limit

    @abstractmethod
    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索内容

        Returns:
            dict: {
                "items": [{"title": ..., "url": ..., ...}],
                "total": int,
                "search_time": float,
                "error": str (optional)
            }
        """
        pass

    def is_available(self) -> bool:
        """检查数据源是否可用"""
        return self.enabled

    def get_info(self) -> dict:
        """获取数据源信息"""
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "language": self.language,
            "category": self.category,
            "enabled": self.enabled,
            "timeout": self.timeout,
            "max_results": self.max_results,
        }


class SourceRegistry:
    """数据源注册中心"""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self._sources = {}
        self._register_builtin_sources()

    def _register_builtin_sources(self):
        """注册内置数据源"""
        # 延迟导入，避免循环依赖
        try:
            from .zhihu import ZhihuSource
            self.register(ZhihuSource(self.config))
        except ImportError:
            pass
        try:
            from .weibo import WeiboSource
            self.register(WeiboSource(self.config))
        except ImportError:
            pass
        try:
            from .bilibili import BilibiliSource
            self.register(BilibiliSource(self.config))
        except ImportError:
            pass
        try:
            from .xiaohongshu import XiaohongshuSource
            self.register(XiaohongshuSource(self.config))
        except ImportError:
            pass
        try:
            from .v2ex import V2EXSource
            self.register(V2EXSource(self.config))
        except ImportError:
            pass
        try:
            from .douban import DoubanSource
            self.register(DoubanSource(self.config))
        except ImportError:
            pass
        try:
            from .github_source import GitHubSource
            self.register(GitHubSource(self.config))
        except ImportError:
            pass
        try:
            from .hackernews_source import HackerNewsSource
            self.register(HackerNewsSource(self.config))
        except ImportError:
            pass
        try:
            from .reddit_source import RedditSource
            self.register(RedditSource(self.config))
        except ImportError:
            pass
        try:
            from .xueqiu import XueqiuSource
            self.register(XueqiuSource(self.config))
        except ImportError:
            pass

    def register(self, source: BaseSource):
        """注册数据源"""
        self._sources[source.name] = source

    def get_source(self, name: str) -> Optional[BaseSource]:
        """获取数据源"""
        return self._sources.get(name)

    def get_available_sources(self, names: Optional[list] = None) -> list:
        """获取可用数据源列表"""
        if names:
            return [n for n in names if n in self._sources and self._sources[n].is_available()]
        return [n for n, s in self._sources.items() if s.is_available()]

    def get_all_sources(self) -> dict:
        """获取所有数据源"""
        return {name: source.get_info() for name, source in self._sources.items()}

    def display(self):
        """显示所有数据源"""
        print("\nInsightPulse 支持的数据源")
        print("=" * 60)

        categories = {}
        for name, source in self._sources.items():
            cat = source.category
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(source)

        category_labels = {
            "chinese_social": "中国社交媒体",
            "chinese_knowledge": "中国知识社区",
            "chinese_finance": "中国财经",
            "chinese_video": "中国视频",
            "international": "国际平台",
            "developer": "开发者平台",
        }

        for cat, sources in sorted(categories.items()):
            label = category_labels.get(cat, cat)
            print(f"\n  [{label}]")
            for source in sources:
                status = "ON " if source.is_available() else "OFF"
                print(f"    {status}  {source.display_name} ({source.name})")
                if source.description:
                    print(f"        {source.description}")

        print(f"\n共 {len(self._sources)} 个数据源")
