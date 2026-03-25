from __future__ import annotations

import email.utils
import html
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .models import MarketEvent


def _parse_dt(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(tz=timezone.utc)
    parsed = email.utils.parsedate_to_datetime(raw)
    if parsed is None:
        return datetime.now(tz=timezone.utc)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _first_text(node: ET.Element, paths: List[str]) -> str:
    for p in paths:
        child = node.find(p)
        if child is not None and child.text:
            return child.text.strip()
    return ""


def _build_headers(source: Dict, http_cfg: Dict) -> Dict[str, str]:
    headers = {
        "User-Agent": http_cfg.get(
            "user_agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        ),
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Connection": "close",
    }
    common_headers = http_cfg.get("headers", {})
    source_headers = source.get("headers", {})
    if isinstance(common_headers, dict):
        headers.update({str(k): str(v) for k, v in common_headers.items()})
    if isinstance(source_headers, dict):
        headers.update({str(k): str(v) for k, v in source_headers.items()})
    return headers


def _download_feed(
    url: str,
    timeout_sec: int,
    retries: int,
    backoff_sec: float,
    headers: Dict[str, str],
) -> bytes:
    last_exc: Optional[Exception] = None
    retries = max(1, retries)
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url=url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_exc = exc
            retryable = exc.code in (408, 425, 429, 500, 502, 503, 504)
            if not retryable:
                break
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last_exc = exc

        if attempt < retries:
            time.sleep(backoff_sec * attempt)

    if last_exc is None:
        raise RuntimeError(f"failed to fetch {url}: unknown error")
    raise RuntimeError(f"failed to fetch {url}: {last_exc}")


def fetch_source(source: Dict, max_events: int = 50, http_cfg: Optional[Dict] = None) -> List[MarketEvent]:
    http_cfg = http_cfg or {}
    url = source["url"]
    source_name = source.get("name", url)
    source_weight = float(source.get("weight", 1.0))
    timeout_sec = int(source.get("timeout_sec", http_cfg.get("timeout_sec", 10)))
    retries = int(source.get("retries", http_cfg.get("retries", 3)))
    backoff_sec = float(source.get("backoff_sec", http_cfg.get("backoff_sec", 1.2)))
    headers = _build_headers(source, http_cfg)

    data = _download_feed(url, timeout_sec, retries, backoff_sec, headers)
    root = ET.fromstring(data)

    events: List[MarketEvent] = []

    items = root.findall(".//item")
    if not items:
        items = root.findall(".//{http://www.w3.org/2005/Atom}entry")

    for item in items[:max_events]:
        title = _first_text(item, ["title", "{http://www.w3.org/2005/Atom}title"])
        summary = _first_text(
            item,
            [
                "description",
                "summary",
                "{http://www.w3.org/2005/Atom}summary",
                "{http://www.w3.org/2005/Atom}content",
            ],
        )
        link = _first_text(item, ["link", "{http://www.w3.org/2005/Atom}id"])
        if not link:
            atom_link = item.find("{http://www.w3.org/2005/Atom}link")
            if atom_link is not None:
                link = atom_link.attrib.get("href", "")
        pub_raw = _first_text(
            item,
            [
                "pubDate",
                "published",
                "updated",
                "{http://www.w3.org/2005/Atom}published",
                "{http://www.w3.org/2005/Atom}updated",
            ],
        )
        if not title:
            continue
        events.append(
            MarketEvent(
                source=source_name,
                title=html.unescape(title),
                summary=html.unescape(summary),
                link=link.strip(),
                published_at=_parse_dt(pub_raw),
                source_weight=source_weight,
            )
        )
    return events


def fetch_all_sources(sources: List[Dict], max_events: int = 50, http_cfg: Optional[Dict] = None) -> List[MarketEvent]:
    http_cfg = http_cfg or {}
    all_events: List[MarketEvent] = []
    with ThreadPoolExecutor(max_workers=min(8, len(sources) or 1)) as pool:
        futures = {pool.submit(fetch_source, s, max_events, http_cfg): s for s in sources}
        for fut in as_completed(futures):
            src = futures[fut]
            try:
                all_events.extend(fut.result())
            except Exception as exc:
                print(f"[警告] 信源抓取失败 [{src.get('name', src.get('url', '?'))}]: {exc}")
    return all_events
