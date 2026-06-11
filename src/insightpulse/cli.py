"""
InsightPulse CLI - 命令行入口

用法:
    insightpulse search <关键词> [--days 30] [--sources zhihu,weibo,bilibili]
    insightpulse trend <关键词> [--days 7]
    insightpulse report <关键词> [--output report.html]
    insightpulse serve [--port 8080]
    insightpulse config
    insightpulse list-sources
"""

import sys
import argparse
import json
from datetime import datetime

from . import __version__
from .core.engine import InsightEngine
from .core.config import Config
from .ui.terminal import TerminalUI
from .ui.web_server import WebServer


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="insightpulse",
        description="InsightPulse - 全平台智能信息聚合与趋势洞察引擎",
        epilog="示例: insightpulse search 'AI大模型' --days 30 --sources zhihu,weibo,bilibili",
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # search 命令
    search_parser = subparsers.add_parser("search", help="搜索指定关键词的最新信息")
    search_parser.add_argument("keyword", help="搜索关键词")
    search_parser.add_argument("--days", type=int, default=30, help="搜索天数范围 (默认: 30)")
    search_parser.add_argument("--sources", type=str, default=None,
                                help="指定数据源，逗号分隔 (默认: 全部)")
    search_parser.add_argument("--limit", type=int, default=50, help="每个源最大结果数 (默认: 50)")
    search_parser.add_argument("--output", type=str, default=None, help="输出文件路径")
    search_parser.add_argument("--format", type=str, default="rich",
                                choices=["rich", "json", "markdown", "html"], help="输出格式")
    search_parser.add_argument("--no-cache", action="store_true", help="禁用缓存")

    # trend 命令
    trend_parser = subparsers.add_parser("trend", help="追踪关键词趋势变化")
    trend_parser.add_argument("keyword", help="追踪关键词")
    trend_parser.add_argument("--days", type=int, default=7, help="追踪天数 (默认: 7)")
    trend_parser.add_argument("--interval", type=int, default=24, help="采样间隔小时 (默认: 24)")

    # report 命令
    report_parser = subparsers.add_parser("report", help="生成完整研究报告")
    report_parser.add_argument("keyword", help="报告主题")
    report_parser.add_argument("--days", type=int, default=30, help="数据范围天数")
    report_parser.add_argument("--output", type=str, default=None, help="输出文件路径")
    report_parser.add_argument("--format", type=str, default="html",
                                choices=["html", "markdown", "json"], help="报告格式")

    # serve 命令
    serve_parser = subparsers.add_parser("serve", help="启动Web可视化面板")
    serve_parser.add_argument("--host", type=str, default="127.0.0.1", help="监听地址")
    serve_parser.add_argument("--port", type=int, default=8080, help="监听端口")

    # config 命令
    config_parser = subparsers.add_parser("config", help="查看/修改配置")
    config_parser.add_argument("--set", type=str, default=None, help="设置配置项 (key=value)")
    config_parser.add_argument("--show", action="store_true", help="显示当前配置")

    # list-sources 命令
    subparsers.add_parser("list-sources", help="列出所有支持的数据源")

    return parser


def cmd_search(args):
    """执行搜索命令"""
    config = Config()
    engine = InsightEngine(config)
    ui = TerminalUI()

    sources = args.sources.split(",") if args.sources else None

    ui.print_header(f"正在搜索: {args.keyword}")
    ui.print_info(f"时间范围: 最近 {args.days} 天")
    if sources:
        ui.print_info(f"数据源: {', '.join(sources)}")

    results = engine.search(
        keyword=args.keyword,
        days=args.days,
        sources=sources,
        limit=args.limit,
        use_cache=not args.no_cache,
    )

    if args.format == "json":
        output = json.dumps(results.to_dict(), ensure_ascii=False, indent=2)
    elif args.format == "markdown":
        output = results.to_markdown()
    elif args.format == "html":
        output = results.to_html()
    else:
        ui.print_results(results)
        return

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        ui.print_success(f"结果已保存到: {args.output}")
    else:
        print(output)


def cmd_trend(args):
    """执行趋势追踪命令"""
    config = Config()
    engine = InsightEngine(config)
    ui = TerminalUI()

    ui.print_header(f"追踪趋势: {args.keyword}")
    trend_data = engine.track_trend(
        keyword=args.keyword,
        days=args.days,
        interval_hours=args.interval,
    )
    ui.print_trend(trend_data)


def cmd_report(args):
    """生成研究报告"""
    config = Config()
    engine = InsightEngine(config)
    ui = TerminalUI()

    ui.print_header(f"生成报告: {args.keyword}")
    report = engine.generate_report(
        topic=args.keyword,
        days=args.days,
        format=args.format,
    )

    output_path = args.output or f"report_{args.keyword}_{datetime.now().strftime('%Y%m%d')}.{args.format}"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)
    ui.print_success(f"报告已生成: {output_path}")


def cmd_serve(args):
    """启动Web服务器"""
    config = Config()
    server = WebServer(config, host=args.host, port=args.port)
    server.start()


def cmd_config(args):
    """配置管理"""
    config = Config()
    if args.show:
        config.display()
    elif args.set:
        key, value = args.set.split("=", 1)
        config.set(key, value)
        print(f"已设置: {key} = {value}")
    else:
        config.display()


def cmd_list_sources(args):
    """列出所有数据源"""
    from .sources.registry import SourceRegistry
    registry = SourceRegistry()
    registry.display()


def main():
    """CLI 主入口"""
    parser = create_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    commands = {
        "search": cmd_search,
        "trend": cmd_trend,
        "report": cmd_report,
        "serve": cmd_serve,
        "config": cmd_config,
        "list-sources": cmd_list_sources,
    }

    try:
        commands[args.command](args)
    except KeyboardInterrupt:
        print("\n操作已取消")
        sys.exit(0)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
