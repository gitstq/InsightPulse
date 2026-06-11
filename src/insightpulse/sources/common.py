"""
数据源公共工具模块

提供HTTP请求、HTML解析等通用功能。
"""

import json
import time
import re
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode, quote
from html.parser import HTMLParser
from typing import Optional


class SimpleHTMLParser(HTMLParser):
    """简易HTML解析器，提取文本和链接"""

    def __init__(self):
        super().__init__()
        self._text_parts = []
        self._links = []
        self._current_tag = None
        self._current_attrs = {}
        self._skip_tags = {"script", "style", "noscript"}

    def handle_starttag(self, tag, attrs):
        self._current_tag = tag
        self._current_attrs = dict(attrs)
        if tag == "a":
            href = self._current_attrs.get("href", "")
            if href:
                self._links.append(href)

    def handle_endtag(self, tag):
        self._current_tag = None

    def handle_data(self, data):
        if self._current_tag not in self._skip_tags:
            text = data.strip()
            if text:
                self._text_parts.append(text)

    def get_text(self) -> str:
        return " ".join(self._text_parts)

    def get_links(self) -> list:
        return self._links


def fetch_url(
    url: str,
    method: str = "GET",
    headers: Optional[dict] = None,
    data: Optional[bytes] = None,
    timeout: int = 15,
    user_agent: Optional[str] = None,
) -> Optional[str]:
    """发起HTTP请求并返回响应文本"""
    default_headers = {
        "User-Agent": user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    if headers:
        default_headers.update(headers)

    req = Request(url, data=data, headers=default_headers, method=method)

    try:
        with urlopen(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if "charset" in content_type:
                charset = content_type.split("charset=")[-1].strip()
            else:
                charset = "utf-8"
            return resp.read().decode(charset, errors="replace")
    except (URLError, HTTPError, OSError) as e:
        return None


def fetch_json(url: str, headers: Optional[dict] = None, timeout: int = 15) -> Optional[dict]:
    """发起HTTP请求并解析JSON响应"""
    text = fetch_url(url, headers=headers, timeout=timeout)
    if text:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
    return None


def extract_text(html: str) -> str:
    """从HTML中提取纯文本"""
    parser = SimpleHTMLParser()
    try:
        parser.feed(html)
        return parser.get_text()
    except Exception:
        # 回退：使用正则去除HTML标签
        text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text


def extract_links(html: str, base_url: str = "") -> list:
    """从HTML中提取链接"""
    parser = SimpleHTMLParser()
    try:
        parser.feed(html)
        return parser.get_links()
    except Exception:
        return re.findall(r'href=["\']([^"\']+)["\']', html)


def clean_html(html: str) -> str:
    """清理HTML，保留基本结构"""
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<p[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#\d+;", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def truncate_text(text: str, max_length: int = 500) -> str:
    """截断文本到指定长度"""
    if len(text) <= max_length:
        return text
    return text[:max_length].rsplit(" ", 1)[0] + "..."


def parse_relative_time(time_str: str) -> Optional[str]:
    """解析相对时间字符串（如"3小时前"、"2天前"）为ISO格式"""
    if not time_str:
        return None

    now = time.time()
    time_str = time_str.strip()

    # 尝试解析中文相对时间
    patterns = [
        (r"(\d+)\s*秒前", lambda m: now - int(m.group(1))),
        (r"(\d+)\s*分钟前", lambda m: now - int(m.group(1)) * 60),
        (r"(\d+)\s*小时前", lambda m: now - int(m.group(1)) * 3600),
        (r"(\d+)\s*天前", lambda m: now - int(m.group(1)) * 86400),
        (r"(\d+)\s*周前", lambda m: now - int(m.group(1)) * 604800),
        (r"(\d+)\s*月前", lambda m: now - int(m.group(1)) * 2592000),
    ]

    for pattern, calc in patterns:
        match = re.search(pattern, time_str)
        if match:
            timestamp = calc(match)
            return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(timestamp))

    # 尝试解析英文相对时间
    en_patterns = [
        (r"(\d+)\s*seconds?\s*ago", lambda m: now - int(m.group(1))),
        (r"(\d+)\s*minutes?\s*ago", lambda m: now - int(m.group(1)) * 60),
        (r"(\d+)\s*hours?\s*ago", lambda m: now - int(m.group(1)) * 3600),
        (r"(\d+)\s*days?\s*ago", lambda m: now - int(m.group(1)) * 86400),
        (r"(\d+)\s*weeks?\s*ago", lambda m: now - int(m.group(1)) * 604800),
        (r"(\d+)\s*months?\s*ago", lambda m: now - int(m.group(1)) * 2592000),
    ]

    for pattern, calc in en_patterns:
        match = re.search(pattern, time_str, re.IGNORECASE)
        if match:
            timestamp = calc(match)
            return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(timestamp))

    return time_str


def rate_limit_wait(min_interval: float = 1.0):
    """请求限速"""
    time.sleep(min_interval)
