import pandas as pd
import pytest

from financial_data_query.sources.fear_greed_index import (
    FearGreedIndexFetcher,
    _HISTORICAL_SYMBOLS,
    _COMPONENT_KEYS,
    _CURRENT_SYMBOL,
)
from financial_data_query.errors import FetchError


# ---------------------------------------------------------------------------
# Synthetic CNN graphdata payload (epoch-ms x, value y, rating)
# ---------------------------------------------------------------------------

def _payload() -> dict:
    return {
        "fear_and_greed": {
            "score": 30.6,
            "rating": "fear",
            "timestamp": "2026-12-08T23:59:59+00:00",
            "previous_close": 31.9,
            "previous_1_week": 32.4,
            "previous_1_month": 24.3,
            "previous_1_year": 40.7,
        },
        "fear_and_greed_historical": {
            "timestamp": 1796774399000.0,
            "data": [
                {"x": 1765238400000.0, "y": 40.9, "rating": "fear"},
                {"x": 1765324800000.0, "y": 35.0, "rating": "fear"},
                {"x": 1765411200000.0, "y": 30.6, "rating": "fear"},
            ],
        },
        "market_volatility_vix": {
            "timestamp": 1796774399000.0,
            "score": 18,
            "rating": "extreme fear",
            "data": [
                {"x": 1765238400000.0, "y": 16.93, "rating": "extreme fear"},
                {"x": 1765324800000.0, "y": 21.83, "rating": "extreme fear"},
            ],
        },
        "junk_bond_demand": {
            "score": 18,
            "rating": "extreme fear",
            "data": [{"x": 1765238400000.0, "y": 1.25, "rating": "extreme fear"}],
        },
    }


@pytest.fixture
def fetcher():
    return FearGreedIndexFetcher()


# ---------------------------------------------------------------------------
# _parse_ts
# ---------------------------------------------------------------------------

def test_parse_ts_epoch_ms():
    ts = FearGreedIndexFetcher._parse_ts(1765238400000.0)
    assert ts == pd.Timestamp("2025-12-09")
    assert ts.tzinfo is None


def test_parse_ts_iso_string():
    ts = FearGreedIndexFetcher._parse_ts("2026-12-08T23:59:59+00:00")
    assert ts == pd.Timestamp("2026-12-08 23:59:59")
    assert ts.tzinfo is None


# ---------------------------------------------------------------------------
# Historical series parsing
# ---------------------------------------------------------------------------

def test_build_series(fetcher):
    df = fetcher._build_series(_payload(), "fear_and_greed_historical")
    assert list(df.columns) == ["value", "rating"]
    assert isinstance(df.index, pd.DatetimeIndex)
    assert len(df) == 3
    assert df["value"].iloc[-1] == 30.6
    assert df.index.is_monotonic_increasing


def test_build_series_drops_missing_values(fetcher):
    payload = {
        "x": {"data": [
            {"x": 1765238400000.0, "y": None, "rating": "fear"},
            {"x": 1765324800000.0, "y": 12.0, "rating": "fear"},
        ]}
    }
    df = fetcher._build_series(payload, "x")
    assert len(df) == 1
    assert df["value"].notna().all()


def test_build_series_missing_node_raises(fetcher):
    with pytest.raises(FetchError):
        fetcher._build_series(_payload(), "does_not_exist")


# ---------------------------------------------------------------------------
# Current snapshot parsing
# ---------------------------------------------------------------------------

def test_build_current(fetcher):
    df = fetcher._build_current(_payload())
    assert len(df) == 1
    assert isinstance(df.index, pd.DatetimeIndex)
    row = df.iloc[0]
    assert row["score"] == 30.6
    assert row["rating"] == "fear"
    assert row["previous_1_year"] == 40.7
    # component sub-scores are included when present
    assert row["market_volatility_vix_score"] == 18
    assert row["market_volatility_vix_rating"] == "extreme fear"


# ---------------------------------------------------------------------------
# fetch() dispatch + symbol validation
# ---------------------------------------------------------------------------

def test_fetch_current(fetcher, monkeypatch):
    monkeypatch.setattr(fetcher, "_get_current_payload", lambda: _payload())
    df = fetcher.fetch(_CURRENT_SYMBOL)
    assert len(df) == 1
    assert df.iloc[0]["score"] == 30.6


def test_fetch_historical_symbol_maps_to_node(fetcher, monkeypatch):
    monkeypatch.setattr(fetcher, "_get_history_payload", lambda start: _payload())
    df = fetcher.fetch("market_volatility_vix")
    assert list(df.columns) == ["value", "rating"]
    assert df["value"].iloc[-1] == 21.83


def test_fetch_invalid_symbol_raises(fetcher, monkeypatch):
    monkeypatch.setattr(fetcher, "_get_history_payload", lambda start: _payload())
    with pytest.raises(FetchError, match="Invalid symbol"):
        fetcher.fetch("not_a_symbol")


# ---------------------------------------------------------------------------
# _resolve_start: date-parameter window resolution + clamping
# ---------------------------------------------------------------------------

def test_resolve_start_none_uses_floor():
    floor = pd.Timestamp.now().normalize() - pd.Timedelta(days=1826)
    assert FearGreedIndexFetcher._resolve_start(None) == floor.strftime("%Y-%m-%d")


def test_resolve_start_clamps_older_than_floor():
    floor = pd.Timestamp.now().normalize() - pd.Timedelta(days=1826)
    resolved = pd.Timestamp(FearGreedIndexFetcher._resolve_start("2015-01-01"))
    assert resolved == floor


def test_resolve_start_recent_passthrough():
    recent = (pd.Timestamp.now().normalize() - pd.Timedelta(days=30)).strftime("%Y-%m-%d")
    assert FearGreedIndexFetcher._resolve_start(recent) == recent


def test_resolve_start_invalid_falls_back_to_floor():
    floor = pd.Timestamp.now().normalize() - pd.Timedelta(days=1826)
    assert FearGreedIndexFetcher._resolve_start("not-a-date") == floor.strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Static consistency
# ---------------------------------------------------------------------------

def test_symbol_map_values_are_distinct():
    assert len(set(_HISTORICAL_SYMBOLS.values())) == len(_HISTORICAL_SYMBOLS)
    assert _HISTORICAL_SYMBOLS["fear_greed"] == "fear_and_greed_historical"


def test_component_keys_covered_by_symbol_map():
    # every component used in the snapshot also has a historical symbol
    for comp in _COMPONENT_KEYS:
        assert comp in _HISTORICAL_SYMBOLS
