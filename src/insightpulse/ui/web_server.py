"""
Web 服务器模块

提供轻量级 Web 可视化面板。
"""

import json
import sqlite3
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from typing import Optional

from ..core.config import Config
from ..core.database import Database


class WebHandler(BaseHTTPRequestHandler):
    """Web 请求处理器"""

    config: Config = None
    db: Database = None

    def do_GET(self):
        """处理 GET 请求"""
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            self._serve_dashboard()
        elif path == "/api/search":
            self._api_search(params)
        elif path == "/api/trend":
            self._api_trend(params)
        elif path == "/api/history":
            self._api_history(params)
        elif path == "/api/stats":
            self._api_stats()
        elif path == "/api/sources":
            self._api_sources()
        else:
            self._send_response(404, "Not Found")

    def _serve_dashboard(self):
        """提供 Web 面板"""
        html = self._generate_dashboard_html()
        self._send_html(html)

    def _api_search(self, params):
        """搜索 API"""
        keyword = params.get("q", [""])[0]
        days = int(params.get("days", ["30"])[0])
        limit = int(params.get("limit", ["50"])[0])

        if not keyword:
            self._send_json({"error": "Missing keyword"}, 400)
            return

        from ..core.engine import InsightEngine
        engine = InsightEngine(self.config)
        result = engine.search(keyword, days=days, limit=limit)
        self._send_json(result.to_dict())

    def _api_trend(self, params):
        """趋势 API"""
        keyword = params.get("q", [""])[0]
        days = int(params.get("days", ["7"])[0])

        if not keyword:
            self._send_json({"error": "Missing keyword"}, 400)
            return

        from ..core.engine import InsightEngine
        engine = InsightEngine(self.config)
        trend = engine.track_trend(keyword, days=days)
        self._send_json(trend.to_dict())

    def _api_history(self, params):
        """搜索历史 API"""
        limit = int(params.get("limit", ["20"])[0])
        history = self.db.get_recent_searches(limit)
        self._send_json({"history": history})

    def _api_stats(self):
        """统计 API"""
        stats = self.db.get_stats()
        self._send_json(stats)

    def _api_sources(self):
        """数据源 API"""
        from ..sources.registry import SourceRegistry
        registry = SourceRegistry(self.config)
        sources = registry.get_all_sources()
        self._send_json(sources)

    def _send_response(self, code: int, message: str):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(message.encode("utf-8"))

    def _send_html(self, html: str):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def _send_json(self, data: dict, code: int = 200):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))

    def log_message(self, format, *args):
        """自定义日志格式"""
        pass  # 静默日志

    def _generate_dashboard_html(self) -> str:
        """生成 Web 面板 HTML"""
        return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>InsightPulse - 全平台智能信息聚合</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0d1117; color: #c9d1d9; min-height: 100vh; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        header { text-align: center; padding: 30px 0; border-bottom: 1px solid #30363d; margin-bottom: 30px; }
        header h1 { color: #58a6ff; font-size: 2em; margin-bottom: 10px; }
        header p { color: #8b949e; }
        .search-box { display: flex; gap: 10px; margin-bottom: 30px; }
        .search-box input { flex: 1; padding: 12px 20px; background: #161b22; border: 1px solid #30363d; border-radius: 8px; color: #c9d1d9; font-size: 16px; }
        .search-box input:focus { outline: none; border-color: #58a6ff; }
        .search-box button { padding: 12px 30px; background: #238636; color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; }
        .search-box button:hover { background: #2ea043; }
        .search-box select { padding: 12px; background: #161b22; border: 1px solid #30363d; border-radius: 8px; color: #c9d1d9; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }
        .stat-card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; text-align: center; }
        .stat-card .value { font-size: 2em; color: #58a6ff; font-weight: bold; }
        .stat-card .label { color: #8b949e; margin-top: 5px; }
        .results { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; }
        .result-item { padding: 15px 0; border-bottom: 1px solid #21262d; }
        .result-item:last-child { border-bottom: none; }
        .result-item h3 { color: #79c0ff; margin-bottom: 5px; }
        .result-item .meta { color: #8b949e; font-size: 0.9em; margin-bottom: 8px; }
        .result-item .summary { color: #c9d1d9; line-height: 1.6; }
        .result-item .source-tag { display: inline-block; padding: 2px 8px; background: #1f2937; border-radius: 4px; font-size: 0.85em; margin-right: 5px; }
        .source-tag.zhihu { background: #0066ff22; color: #58a6ff; }
        .source-tag.weibo { background: #ff450022; color: #ff6b35; }
        .source-tag.bilibili { background: #fb729922; color: #fb7299; }
        .source-tag.github { background: #23863622; color: #3fb950; }
        .loading { text-align: center; padding: 40px; color: #8b949e; }
        .history { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; margin-top: 20px; }
        .history h2 { color: #79c0ff; margin-bottom: 15px; }
        .history-item { padding: 8px 0; border-bottom: 1px solid #21262d; display: flex; justify-content: space-between; }
        .history-item .keyword { color: #c9d1d9; }
        .history-item .info { color: #8b949e; font-size: 0.9em; }
        footer { text-align: center; padding: 30px 0; color: #484f58; }
        a { color: #58a6ff; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>InsightPulse</h1>
            <p>全平台智能信息聚合与趋势洞察引擎</p>
        </header>

        <div class="search-box">
            <input type="text" id="searchInput" placeholder="输入关键词搜索全平台内容..." />
            <select id="daysSelect">
                <option value="7">最近7天</option>
                <option value="30" selected>最近30天</option>
                <option value="90">最近90天</option>
            </select>
            <button onclick="doSearch()">搜索</button>
        </div>

        <div class="stats" id="stats">
            <div class="stat-card"><div class="value" id="totalSearches">-</div><div class="label">搜索次数</div></div>
            <div class="stat-card"><div class="value" id="totalItems">-</div><div class="label">内容条目</div></div>
            <div class="stat-card"><div class="value" id="totalKeywords">-</div><div class="label">追踪关键词</div></div>
            <div class="stat-card"><div class="value" id="totalSources">-</div><div class="label">数据源</div></div>
        </div>

        <div id="results" class="results" style="display:none;">
            <div id="resultsContent"></div>
        </div>

        <div id="loading" class="loading" style="display:none;">
            正在搜索全平台...
        </div>

        <div class="history" id="historySection">
            <h2>最近搜索</h2>
            <div id="historyList"></div>
        </div>

        <footer>
            InsightPulse v1.0.0 | MIT License | Cross-Platform Intelligence Engine
        </footer>
    </div>

    <script>
        async function doSearch() {
            const keyword = document.getElementById('searchInput').value.trim();
            if (!keyword) return;
            const days = document.getElementById('daysSelect').value;

            document.getElementById('loading').style.display = 'block';
            document.getElementById('results').style.display = 'none';

            try {
                const resp = await fetch('/api/search?q=' + encodeURIComponent(keyword) + '&days=' + days);
                const data = await resp.json();
                displayResults(data);
            } catch (e) {
                document.getElementById('resultsContent').innerHTML = '<p style="color:#f85149">搜索失败: ' + e.message + '</p>';
                document.getElementById('results').style.display = 'block';
            } finally {
                document.getElementById('loading').style.display = 'none';
            }
        }

        function displayResults(data) {
            let html = '<h2 style="color:#79c0ff;margin-bottom:15px">搜索结果: ' + data.keyword + ' (' + data.total_items + '条)</h2>';

            const sourceLabels = {zhihu:'知乎',weibo:'微博',bilibili:'B站',xiaohongshu:'小红书',v2ex:'V2EX',douban:'豆瓣',github:'GitHub',hackernews:'HN',reddit:'Reddit',youtube:'YouTube',xueqiu:'雪球'};

            data.items.forEach(function(item) {
                html += '<div class="result-item">';
                html += '<span class="source-tag ' + item.source + '">' + (sourceLabels[item.source] || item.source) + '</span>';
                html += '<h3><a href="' + item.url + '" target="_blank">' + item.title + '</a></h3>';
                html += '<div class="meta">';
                if (item.author) html += '@' + item.author + ' | ';
                if (item.published_at) html += item.published_at.substring(0,10) + ' | ';
                const eng = item.engagement || {};
                const engParts = [];
                if (eng.likes) engParts.push('赞:' + eng.likes);
                if (eng.comments) engParts.push('评:' + eng.comments);
                if (eng.stars) engParts.push('Star:' + eng.stars);
                if (eng.views) engParts.push('阅:' + eng.views);
                if (engParts.length) html += engParts.join(' | ');
                html += '</div>';
                if (item.summary) html += '<div class="summary">' + item.summary + '</div>';
                html += '</div>';
            });

            document.getElementById('resultsContent').innerHTML = html;
            document.getElementById('results').style.display = 'block';
        }

        async function loadStats() {
            try {
                const resp = await fetch('/api/stats');
                const data = await resp.json();
                document.getElementById('totalSearches').textContent = data.total_searches || 0;
                document.getElementById('totalItems').textContent = data.total_items || 0;
                document.getElementById('totalKeywords').textContent = data.unique_keywords || 0;
                document.getElementById('totalSources').textContent = (data.sources || []).length;
            } catch(e) {}
        }

        async function loadHistory() {
            try {
                const resp = await fetch('/api/history');
                const data = await resp.json();
                let html = '';
                (data.history || []).forEach(function(item) {
                    html += '<div class="history-item">';
                    html += '<span class="keyword">' + item.keyword + '</span>';
                    html += '<span class="info">' + item.total_items + '条 | ' + item.timestamp.substring(0,16) + '</span>';
                    html += '</div>';
                });
                if (!html) html = '<p style="color:#8b949e">暂无搜索记录</p>';
                document.getElementById('historyList').innerHTML = html;
            } catch(e) {}
        }

        document.getElementById('searchInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') doSearch();
        });

        loadStats();
        loadHistory();
    </script>
</body>
</html>"""


class WebServer:
    """Web 可视化面板服务器"""

    def __init__(self, config: Config, host: str = "127.0.0.1", port: int = 8080):
        self.config = config
        self.host = host
        self.port = port
        self.db = Database(config)

    def start(self):
        """启动 Web 服务器"""
        WebHandler.config = self.config
        WebHandler.db = self.db

        server = HTTPServer((self.host, self.port), WebHandler)
        print(f"\n  InsightPulse Web 面板已启动")
        print(f"  地址: http://{self.host}:{self.port}")
        print(f"  按 Ctrl+C 停止\n")

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n  Web 面板已停止")
            server.server_close()
