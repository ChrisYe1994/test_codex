from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, Iterable, List

from .models import MarketEvent


class EventStore:
    def __init__(self, db_path: str = "data/events.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path.as_posix())
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT,
                link TEXT,
                published_at TEXT NOT NULL,
                impact_score INTEGER NOT NULL,
                matched_assets TEXT NOT NULL,
                matched_keywords TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        self.conn.commit()

    def insert_if_new(self, event: MarketEvent) -> bool:
        cur = self.conn.cursor()
        cur.execute("SELECT 1 FROM events WHERE event_id = ?", (event.event_id,))
        if cur.fetchone():
            return False
        cur.execute(
            """
            INSERT INTO events (
                event_id, source, title, summary, link, published_at,
                impact_score, matched_assets, matched_keywords
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.event_id,
                event.source,
                event.title,
                event.summary,
                event.link,
                event.published_at_iso,
                event.impact_score,
                json.dumps(event.matched_assets, ensure_ascii=False),
                json.dumps(event.matched_keywords, ensure_ascii=False),
            ),
        )
        self.conn.commit()
        return True

    def insert_many_if_new(self, events: Iterable[MarketEvent]) -> List[MarketEvent]:
        new_events: List[MarketEvent] = []
        for event in events:
            if self.insert_if_new(event):
                new_events.append(event)
        return new_events

    def get_latest(self, limit: int = 20) -> List[Dict]:
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT source, title, published_at, impact_score, matched_assets, matched_keywords, link
            FROM events
            ORDER BY datetime(published_at) DESC
            LIMIT ?
            """,
            (max(1, int(limit)),),
        )
        rows = cur.fetchall()
        out: List[Dict] = []
        for row in rows:
            out.append(
                {
                    "source": row[0],
                    "title": row[1],
                    "published_at": row[2],
                    "impact_score": row[3],
                    "matched_assets": json.loads(row[4]) if row[4] else [],
                    "matched_keywords": json.loads(row[5]) if row[5] else [],
                    "link": row[6],
                }
            )
        return out

    def close(self) -> None:
        self.conn.close()
