from __future__ import annotations

from datetime import datetime, timezone
from math import exp
from typing import Dict, Iterable, List

from .models import MarketEvent


def _contains_any(text: str, words: Iterable[str]) -> List[str]:
    text_l = text.lower()
    return [w for w in words if w.lower() in text_l]


def _recency_score(published_at: datetime) -> int:
    now = datetime.now(tz=timezone.utc)
    age_hours = max((now - published_at.astimezone(timezone.utc)).total_seconds() / 3600.0, 0)
    return int(20 * exp(-age_hours / 12))


def score_event(
    event: MarketEvent,
    asset_keywords: Dict[str, List[str]],
    impact_keywords: Dict[str, int],
) -> MarketEvent:
    text = f"{event.title} {event.summary}".lower()

    matched_assets = []
    for asset, keywords in asset_keywords.items():
        if _contains_any(text, keywords):
            matched_assets.append(asset)

    matched_kws = []
    kw_score = 0
    for kw, value in impact_keywords.items():
        if kw.lower() in text:
            matched_kws.append(kw)
            kw_score += int(value)

    source_score = int(10 * event.source_weight)
    asset_bonus = 5 * min(len(matched_assets), 3)
    freshness = _recency_score(event.published_at)

    total = min(100, kw_score + source_score + asset_bonus + freshness)
    event.matched_assets = matched_assets
    event.matched_keywords = matched_kws
    event.impact_score = total
    return event


def score_events(
    events: List[MarketEvent],
    asset_keywords: Dict[str, List[str]],
    impact_keywords: Dict[str, int],
) -> List[MarketEvent]:
    return [score_event(e, asset_keywords, impact_keywords) for e in events]
