"""
缓存管理模块

使用文件系统缓存搜索结果，避免重复请求。
"""

import json
import hashlib
import time
from pathlib import Path
from typing import Optional

from .config import Config


class CacheManager:
    """搜索结果缓存管理器"""

    def __init__(self, config: Config):
        self.config = config
        self.cache_dir = Path(config.cache_dir)
        self.ttl = config.cache_ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_key(self, keyword: str, source: str, days: int) -> str:
        """生成缓存键"""
        raw = f"{keyword}:{source}:{days}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _cache_path(self, key: str) -> Path:
        """获取缓存文件路径"""
        return self.cache_dir / f"{key}.json"

    def get(self, keyword: str, source: str, days: int) -> Optional[dict]:
        """获取缓存"""
        key = self._cache_key(keyword, source, days)
        path = self._cache_path(key)

        if not path.exists():
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # 检查过期
            cached_time = data.get("cached_at", 0)
            if time.time() - cached_time > self.ttl:
                path.unlink()
                return None

            return data.get("result")
        except (json.JSONDecodeError, KeyError):
            path.unlink()
            return None

    def set(self, keyword: str, source: str, days: int, result: dict):
        """设置缓存"""
        key = self._cache_key(keyword, source, days)
        path = self._cache_path(key)

        data = {
            "cached_at": time.time(),
            "keyword": keyword,
            "source": source,
            "days": days,
            "result": result,
        }

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except OSError:
            pass

    def clear(self, keyword: Optional[str] = None):
        """清除缓存"""
        if keyword:
            # 只清除特定关键词的缓存
            for file in self.cache_dir.glob("*.json"):
                try:
                    with open(file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if data.get("keyword") == keyword:
                        file.unlink()
                except (json.JSONDecodeError, KeyError):
                    pass
        else:
            # 清除所有缓存
            for file in self.cache_dir.glob("*.json"):
                file.unlink()

    def stats(self) -> dict:
        """缓存统计"""
        files = list(self.cache_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in files if f.exists())
        return {
            "cache_count": len(files),
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / 1024 / 1024, 2),
            "cache_dir": str(self.cache_dir),
        }
