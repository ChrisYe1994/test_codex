from datetime import datetime, timezone

from src.models import MarketEvent
from src.scoring import score_event


def test_score_event_hits_keywords_and_assets() -> None:
    event = MarketEvent(
        source="test",
        title="Fed signals rate hike as inflation stays high",
        summary="US dollar jumps and stock market volatility rises.",
        link="http://example.com",
        published_at=datetime.now(tz=timezone.utc),
        source_weight=1.0,
    )
    assets = {
        "rates": ["fed", "inflation", "yield"],
        "fx": ["dollar", "usd"],
        "equity_index": ["stock market"],
    }
    kws = {"rate hike": 25, "inflation": 20}

    out = score_event(event, assets, kws)
    assert out.impact_score > 0
    assert "rates" in out.matched_assets
    assert "rate hike" in out.matched_keywords
