from __future__ import annotations

import argparse
from typing import Dict, Iterable, List

from .config_loader import load_config
from .pipeline import run_daemon, run_once
from .storage import EventStore

ASSET_LABELS_ZH = {
    "equity_index": "股指",
    "rates": "利率",
    "fx": "外汇",
    "energy": "能源",
    "metals": "金属",
    "agri": "农产品",
}

KEYWORD_LABELS_ZH = {
    "rate hike": "加息",
    "rate cut": "降息",
    "inflation": "通胀",
    "tariff": "关税",
    "sanction": "制裁",
    "war": "战争",
    "ceasefire": "停火",
    "default": "违约",
    "bankruptcy": "破产",
    "guidance": "业绩指引",
    "earnings": "财报",
    "opec": "欧佩克",
    "earthquake": "地震",
    "hurricane": "飓风",
    "election": "选举",
    "stimulus": "刺激政策",
    "export ban": "出口禁令",
    "shutdown": "停摆",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="市场事件情报系统")
    parser.add_argument("--config", default="config/config.example.json", help="配置文件路径")
    parser.add_argument("--db", default="data/events.db", help="SQLite 数据库路径")
    parser.add_argument("--daemon", action="store_true", help="持续轮询运行")
    parser.add_argument("--show-latest", type=int, default=0, help="仅展示最新N条事件并退出")
    return parser.parse_args()


def _join_zh(values: Iterable[str], mapping: Dict[str, str]) -> str:
    vals = [mapping.get(x.lower(), mapping.get(x, x)) for x in values]
    return "、".join(vals) if vals else "-"


def _print_latest(rows: List[Dict]) -> None:
    if not rows:
        print("[信息] 暂无事件数据。")
        return
    print(f"[信息] 最新事件共 {len(rows)} 条")
    for i, row in enumerate(rows, start=1):
        assets = _join_zh(row.get("matched_assets", []), ASSET_LABELS_ZH)
        keywords = _join_zh(row.get("matched_keywords", []), KEYWORD_LABELS_ZH)
        print(f"\n[{i}] 分数={row['impact_score']} 时间={row['published_at']}")
        print(f"标题: {row['title']}")
        print(f"来源: {row['source']}")
        print(f"影响资产: {assets}")
        print(f"关键词: {keywords}")
        print(f"链接: {row['link']}")


def main() -> None:
    args = parse_args()
    store = EventStore(args.db)
    try:
        if args.show_latest > 0:
            rows = store.get_latest(limit=args.show_latest)
            _print_latest(rows)
            return

        config = load_config(args.config)
        if args.daemon:
            run_daemon(config, store)
        else:
            events = run_once(config, store)
            print(f"[信息] 执行完成，新增事件={len(events)}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
