"""
配置管理模块

管理 InsightPulse 的全局配置，支持环境变量和配置文件。
"""

import os
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


DEFAULT_CONFIG_DIR = Path.home() / ".insightpulse"
DEFAULT_DB_PATH = DEFAULT_CONFIG_DIR / "insightpulse.db"
DEFAULT_CACHE_DIR = DEFAULT_CONFIG_DIR / "cache"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.json"


@dataclass
class SourceConfig:
    """单个数据源的配置"""
    enabled: bool = True
    timeout: int = 15
    max_results: int = 50
    rate_limit: float = 1.0  # 请求间隔（秒）


@dataclass
class Config:
    """全局配置"""
    # 数据库
    db_path: str = str(DEFAULT_DB_PATH)
    cache_dir: str = str(DEFAULT_CACHE_DIR)
    cache_ttl: int = 3600  # 缓存过期时间（秒）

    # 搜索默认值
    default_days: int = 30
    default_limit: int = 50
    default_format: str = "rich"

    # Web UI
    web_host: str = "127.0.0.1"
    web_port: int = 8080

    # 输出
    output_dir: str = "./output"
    language: str = "zh-CN"

    # 高级选项
    max_concurrent_sources: int = 5
    request_timeout: int = 20
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    )
    retry_count: int = 3
    retry_delay: float = 2.0

    # 数据源配置
    sources: dict = field(default_factory=lambda: {
        "zhihu": SourceConfig(timeout=15, max_results=30),
        "weibo": SourceConfig(timeout=15, max_results=50),
        "bilibili": SourceConfig(timeout=15, max_results=30),
        "xiaohongshu": SourceConfig(timeout=15, max_results=30),
        "douyin": SourceConfig(timeout=15, max_results=30),
        "wechat": SourceConfig(timeout=15, max_results=20),
        "v2ex": SourceConfig(timeout=15, max_results=30),
        "xueqiu": SourceConfig(timeout=15, max_results=30),
        "douban": SourceConfig(timeout=15, max_results=30),
        "github": SourceConfig(timeout=15, max_results=30),
        "hackernews": SourceConfig(timeout=15, max_results=30),
        "reddit": SourceConfig(timeout=15, max_results=30),
        "youtube": SourceConfig(timeout=20, max_results=20),
    })

    def __post_init__(self):
        """初始化后确保目录存在"""
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_file(cls, path: Optional[str] = None) -> "Config":
        """从配置文件加载"""
        config_path = Path(path) if path else DEFAULT_CONFIG_FILE
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(**data)
        return cls()

    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量加载"""
        config = cls()
        env_mapping = {
            "INSIGHTPULSE_DB_PATH": "db_path",
            "INSIGHTPULSE_CACHE_DIR": "cache_dir",
            "INSIGHTPULSE_LANGUAGE": "language",
            "INSIGHTPULSE_WEB_PORT": "web_port",
            "INSIGHTPULSE_WEB_HOST": "web_host",
            "INSIGHTPULSE_OUTPUT_DIR": "output_dir",
        }
        for env_key, attr in env_mapping.items():
            value = os.environ.get(env_key)
            if value is not None:
                if attr == "web_port":
                    setattr(config, attr, int(value))
                else:
                    setattr(config, attr, value)
        return config

    def save(self, path: Optional[str] = None):
        """保存配置到文件"""
        config_path = Path(path) if path else DEFAULT_CONFIG_FILE
        config_path.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(self)
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def set(self, key: str, value: str):
        """设置配置项"""
        if hasattr(self, key):
            current = getattr(self, key)
            if isinstance(current, int):
                value = int(value)
            elif isinstance(current, float):
                value = float(value)
            elif isinstance(current, bool):
                value = value.lower() in ("true", "1", "yes")
            setattr(self, key, value)
            self.save()
        else:
            raise KeyError(f"未知配置项: {key}")

    def display(self):
        """显示当前配置"""
        print("InsightPulse 配置")
        print("=" * 50)
        attrs = [
            ("数据库路径", self.db_path),
            ("缓存目录", self.cache_dir),
            ("缓存TTL", f"{self.cache_ttl}秒"),
            ("默认搜索天数", self.default_days),
            ("默认结果数", self.default_limit),
            ("输出格式", self.default_format),
            ("Web地址", f"{self.web_host}:{self.web_port}"),
            ("输出目录", self.output_dir),
            ("语言", self.language),
            ("并发数", self.max_concurrent_sources),
            ("请求超时", f"{self.request_timeout}秒"),
        ]
        for name, value in attrs:
            print(f"  {name}: {value}")

        print("\n已启用数据源:")
        for name, cfg in self.sources.items():
            if isinstance(cfg, dict):
                enabled = cfg.get("enabled", True)
            else:
                enabled = cfg.enabled
            status = "✓" if enabled else "✗"
            print(f"  {status} {name}")
