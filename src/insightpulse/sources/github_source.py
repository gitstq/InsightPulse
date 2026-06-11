"""
GitHub 数据源

通过 GitHub API 搜索仓库和代码。
"""

import json
import re
import time
from typing import Optional

from .registry import BaseSource
from .common import fetch_json, rate_limit_wait


class GitHubSource(BaseSource):
    """GitHub 数据源"""

    name = "github"
    display_name = "GitHub"
    description = "全球最大的代码托管平台，开源项目和技术趋势"
    language = "en"
    category = "developer"

    SEARCH_REPOS_URL = "https://api.github.com/search/repositories"
    SEARCH_ISSUES_URL = "https://api.github.com/search/issues"

    def search(self, keyword: str, days: int = 30, limit: int = 50) -> dict:
        """搜索GitHub仓库和Issues"""
        start_time = time.time()
        items = []

        # 搜索仓库
        repo_items = self._search_repos(keyword, min(limit // 2, 25))
        items.extend(repo_items)
        rate_limit_wait(self.rate_limit)

        # 搜索Issues/讨论
        issue_items = self._search_issues(keyword, min(limit // 2, 25))
        items.extend(issue_items)

        search_time = time.time() - start_time
        return {
            "items": items[:limit],
            "total": len(items),
            "search_time": round(search_time, 3),
        }

    def _search_repos(self, keyword: str, limit: int) -> list:
        """搜索GitHub仓库"""
        items = []
        params = {
            "q": keyword,
            "sort": "stars",
            "order": "desc",
            "per_page": limit,
        }

        url = f"{self.SEARCH_REPOS_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "InsightPulse/1.0",
        }

        data = fetch_json(url, headers=headers, timeout=self.timeout)
        if not data:
            return items

        for repo in data.get("items", []):
            try:
                item = self._parse_repo(repo)
                if item:
                    items.append(item)
            except Exception:
                continue

        return items

    def _search_issues(self, keyword: str, limit: int) -> list:
        """搜索GitHub Issues"""
        items = []
        params = {
            "q": f"{keyword} is:issue is:open sort:updated-desc",
            "per_page": limit,
        }

        url = f"{self.SEARCH_ISSUES_URL}?{'&'.join(f'{k}={v}' for k, v in params.items())}"
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "InsightPulse/1.0",
        }

        data = fetch_json(url, headers=headers, timeout=self.timeout)
        if not data:
            return items

        for issue in data.get("items", []):
            try:
                item = self._parse_issue(issue)
                if item:
                    items.append(item)
            except Exception:
                continue

        return items

    def _parse_repo(self, repo: dict) -> Optional[dict]:
        """解析仓库信息"""
        name = repo.get("full_name", "") or repo.get("name", "")
        if not name:
            return None

        description = repo.get("description", "") or ""
        summary = description[:300] if description else name

        owner = repo.get("owner", {})
        author = owner.get("login", "") if owner else ""

        engagement = {
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "watchers": repo.get("watchers_count", 0),
            "issues": repo.get("open_issues_count", 0),
        }

        # 语言标签
        language = repo.get("language", "")
        tags = [language] if language else []

        # Topics
        topics = repo.get("topics", [])
        tags.extend(topics)

        # 时间
        updated = repo.get("updated_at", "")
        created = repo.get("created_at", "")

        return {
            "title": name,
            "url": repo.get("html_url", ""),
            "source": self.name,
            "author": author,
            "content": description[:2000],
            "summary": summary,
            "published_at": updated or created,
            "engagement": engagement,
            "tags": tags,
            "content_type": "repo",
            "language": "en",
        }

    def _parse_issue(self, issue: dict) -> Optional[dict]:
        """解析Issue信息"""
        title = issue.get("title", "")
        if not title:
            return None

        body = issue.get("body", "") or ""
        summary = body[:300] if body else title

        user = issue.get("user", {})
        author = user.get("login", "") if user else ""

        engagement = {
            "comments": issue.get("comments", 0),
            "reactions": sum(
                issue.get("reactions", {}).get(k, 0)
                for k in ["+1", "-1", "laugh", "hooray", "confused", "heart", "rocket", "eyes"]
            ),
        }

        labels = issue.get("labels", [])
        tags = [l.get("name", "") for l in labels if l.get("name")]

        return {
            "title": title,
            "url": issue.get("html_url", ""),
            "source": self.name,
            "author": author,
            "content": body[:2000],
            "summary": summary,
            "published_at": issue.get("updated_at", "") or issue.get("created_at", ""),
            "engagement": engagement,
            "tags": tags,
            "content_type": "issue",
            "language": "en",
        }
