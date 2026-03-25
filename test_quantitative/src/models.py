from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from typing import List


@dataclass
class MarketEvent:
    source: str
    title: str
    summary: str
    link: str
    published_at: datetime
    source_weight: float = 1.0
    matched_assets: List[str] = field(default_factory=list)
    matched_keywords: List[str] = field(default_factory=list)
    impact_score: int = 0

    @property
    def event_id(self) -> str:
        key = f"{self.source}|{self.title}|{self.link}".strip().lower()
        return sha256(key.encode("utf-8")).hexdigest()

    @property
    def published_at_iso(self) -> str:
        dt = self.published_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
