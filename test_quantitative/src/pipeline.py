from __future__ import annotations

import time
from typing import Dict, List

from .collector import fetch_all_sources
from .models import MarketEvent
from .notifier import notify
from .scoring import score_events
from .storage import EventStore


def run_once(config: Dict, store: EventStore) -> List[MarketEvent]:
    raw = fetch_all_sources(
        config["sources"],
        max_events=int(config.get("max_events_per_source", 50)),
        http_cfg=config.get("http", {}),
    )
    scored = score_events(raw, config["asset_keywords"], config["impact_keywords"])
    new_events = store.insert_many_if_new(scored)
    notify(
        new_events,
        threshold=int(config["alert_score_threshold"]),
        webhook_cfg=config.get("webhook", {}),
    )
    return new_events


def run_daemon(config: Dict, store: EventStore) -> None:
    poll = int(config.get("poll_interval_sec", 300))
    while True:
        try:
            new_events = run_once(config, store)
            print(f"[信息] 本轮完成，新增事件={len(new_events)}")
        except Exception as exc:
            print(f"[错误] 本轮执行失败: {exc}")
        time.sleep(poll)
