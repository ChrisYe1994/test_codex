from __future__ import annotations

import json
import urllib.request
from typing import Dict, Iterable

from .models import MarketEvent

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


def _to_zh_assets(assets: Iterable[str]) -> str:
    vals = [ASSET_LABELS_ZH.get(x, x) for x in assets]
    return "、".join(vals) if vals else "-"


def _to_zh_keywords(keywords: Iterable[str]) -> str:
    vals = [KEYWORD_LABELS_ZH.get(x.lower(), x) for x in keywords]
    return "、".join(vals) if vals else "-"


def format_alert(event: MarketEvent) -> str:
    assets = _to_zh_assets(event.matched_assets)
    kws = _to_zh_keywords(event.matched_keywords)
    return (
        f"[告警 分数={event.impact_score}] {event.title}\n"
        f"来源={event.source} 影响资产={assets} 关键词={kws}\n"
        f"时间={event.published_at_iso}\n"
        f"链接={event.link}\n"
    )


def send_webhook(webhook_cfg: Dict, text: str) -> None:
    if not webhook_cfg.get("enabled"):
        return
    url = webhook_cfg.get("url", "")
    if not url:
        return
    timeout_sec = int(webhook_cfg.get("timeout_sec", 5))
    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(url=url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout_sec):
        pass


def notify(events: Iterable[MarketEvent], threshold: int, webhook_cfg: Dict) -> None:
    for e in sorted(events, key=lambda x: x.impact_score, reverse=True):
        if e.impact_score < threshold:
            continue
        msg = format_alert(e)
        print(msg)
        try:
            send_webhook(webhook_cfg, msg)
        except Exception as exc:
            print(f"[警告] webhook 发送失败: {exc}")
