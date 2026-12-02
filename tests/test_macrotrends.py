import json
import os
import time
import pytest
import pandas as pd
from unittest import mock

import financial_data_query.sources.macrotrends as mt_module
from financial_data_query.sources.macrotrends import MacrotrendsFetcher, _SYMBOL_MAP
from financial_data_query.errors import FetchError


def _fake_api_payload(n=5):
    """Fake JSON payload shaped like macrotrends /economic-data/ response."""
    base_ms = 1_700_000_000_000  # 2023-11-14
    data = [[base_ms + i * 86_400_000, 5.0 + i * 0.1] for i in range(n)]
    return {"data": data}


class TestMacrotrendsFetcher:
    @pytest.fixture
    def fetcher(self):
        MacrotrendsFetcher._json_cache.clear()
        return MacrotrendsFetcher()

    def teardown_method(self):
        MacrotrendsFetcher._json_cache.clear()

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "macrotrends"

    def test_symbol_map_has_known_entries(self):
        assert "bb_high_yield_oas" in _SYMBOL_MAP
        assert "ccc_high_yield_oas" in _SYMBOL_MAP

    def test_invalid_symbol_raises(self, fetcher):
        with pytest.raises(FetchError, match="Invalid symbol"):
            fetcher.fetch("nonexistent_symbol")


class TestMacrotrendsFreshness:
    def test_is_today_true_for_fresh_file(self, tmp_path):
        p = tmp_path / "macrotrends_3006.json"
        p.write_text("{}")
        assert MacrotrendsFetcher._is_today(str(p)) is True

    def test_is_today_false_for_stale_file(self, tmp_path):
        p = tmp_path / "macrotrends_3006.json"
        p.write_text("{}")
        old = time.time() - 86400 * 2
        os.utime(p, (old, old))
        assert MacrotrendsFetcher._is_today(str(p)) is False

    def test_is_today_false_for_missing_file(self, tmp_path):
        assert MacrotrendsFetcher._is_today(str(tmp_path / "nope.json")) is False


class TestMacrotrendsCacheFlow:
    @pytest.fixture
    def fetcher(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mt_module, "XLS_CACHE_DIR", str(tmp_path))
        MacrotrendsFetcher._json_cache.clear()
        return MacrotrendsFetcher()

    def teardown_method(self):
        MacrotrendsFetcher._json_cache.clear()

    def test_loads_from_disk_cache_when_fresh(self, fetcher, tmp_path):
        payload = _fake_api_payload()
        path = fetcher._cache_path(3006)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(payload, f)

        with mock.patch.object(fetcher, "_fetch_via_browser") as browser:
            df = fetcher._get_data("bb_high_yield_oas")
        browser.assert_not_called()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 5
        assert "value" in df.columns
        assert isinstance(df.index, pd.DatetimeIndex)

    def test_deletes_stale_cache_before_fetch(self, fetcher, tmp_path):
        path = fetcher._cache_path(3006)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(_fake_api_payload(), f)
        old = time.time() - 86400 * 2
        os.utime(path, (old, old))

        payload = _fake_api_payload()

        def fake_browser(pid, slug, freq):
            assert not os.path.exists(path), "stale file should be deleted"
            return payload["data"]

        with mock.patch.object(fetcher, "_fetch_via_browser", side_effect=fake_browser):
            df = fetcher._get_data("bb_high_yield_oas")
        assert len(df) == 5

    def test_in_memory_cache_avoids_disk_read(self, fetcher, tmp_path):
        payload = _fake_api_payload()
        path = fetcher._cache_path(3006)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(payload, f)

        # First call populates memory cache
        fetcher._get_data("bb_high_yield_oas")
        # Second call should use memory cache, not disk
        with mock.patch.object(fetcher, "_load_cached_json", return_value=None) as disk:
            df = fetcher._get_data("bb_high_yield_oas")
        disk.assert_not_called()
        assert len(df) == 5

    def test_saves_json_cache_after_browser_fetch(self, fetcher, tmp_path):
        payload = _fake_api_payload()
        with mock.patch.object(fetcher, "_fetch_via_browser", return_value=payload["data"]):
            fetcher._get_data("bb_high_yield_oas")
        path = fetcher._cache_path(3006)
        assert os.path.exists(path)
        with open(path) as f:
            saved = json.load(f)
        assert "data" in saved


class TestMacrotrendsParseData:
    @pytest.fixture
    def fetcher(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mt_module, "XLS_CACHE_DIR", str(tmp_path))
        MacrotrendsFetcher._json_cache.clear()
        return MacrotrendsFetcher()

    def teardown_method(self):
        MacrotrendsFetcher._json_cache.clear()

    def test_parses_ms_epoch_to_datetimeindex(self, fetcher):
        payload = _fake_api_payload(3)
        with mock.patch.object(fetcher, "_fetch_via_browser", return_value=payload["data"]):
            df = fetcher._get_data("bb_high_yield_oas")
        assert isinstance(df.index, pd.DatetimeIndex)
        assert df.index.name == "date"
        assert len(df) == 3

    def test_coerces_non_numeric_to_nan(self, fetcher):
        data = [[1_700_000_000_000, 5.0], [1_700_086_400_000, "bad"], [1_700_172_800_000, 7.0]]
        with mock.patch.object(fetcher, "_fetch_via_browser", return_value=data):
            df = fetcher._get_data("bb_high_yield_oas")
        assert len(df) == 2  # "bad" row dropped

    def test_deduplicates_dates(self, fetcher):
        ts = 1_700_000_000_000
        data = [[ts, 5.0], [ts, 6.0]]
        with mock.patch.object(fetcher, "_fetch_via_browser", return_value=data):
            df = fetcher._get_data("bb_high_yield_oas")
        assert len(df) == 1


class TestMacrotrendsFetchFlow:
    @pytest.fixture
    def fetcher(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mt_module, "XLS_CACHE_DIR", str(tmp_path))
        MacrotrendsFetcher._json_cache.clear()
        # Pre-populate memory cache
        payload = _fake_api_payload(5)
        MacrotrendsFetcher._json_cache[3006] = payload["data"]
        return MacrotrendsFetcher()

    def teardown_method(self):
        MacrotrendsFetcher._json_cache.clear()

    def test_fetch_returns_value_column(self, fetcher):
        result = fetcher.fetch("bb_high_yield_oas")
        assert isinstance(result, pd.DataFrame)
        assert "value" in result.columns
        assert len(result) == 5

    def test_fetch_with_date_range(self, fetcher):
        result = fetcher.fetch("bb_high_yield_oas", start="2023-11-15", end="2023-11-18")
        assert len(result) == 3

    def test_batch_fetch_multiple_symbols(self, fetcher, tmp_path, monkeypatch):
        # Also pre-populate ccc cache
        payload = _fake_api_payload(3)
        MacrotrendsFetcher._json_cache[3094] = payload["data"]
        results = fetcher.batch_fetch(["bb_high_yield_oas", "ccc_high_yield_oas"])
        assert set(results) == {"bb_high_yield_oas", "ccc_high_yield_oas"}
        assert len(results["bb_high_yield_oas"]) == 5
        assert len(results["ccc_high_yield_oas"]) == 3


class TestMacrotrendsRegistration:
    def test_macrotrends_is_registered(self):
        from financial_data_query.registry import Registry
        assert Registry.is_registered("macrotrends")

    def test_fetcher_inherits_base(self):
        from financial_data_query.base import DataSourceFetcher
        fetcher = MacrotrendsFetcher()
        assert isinstance(fetcher, DataSourceFetcher)
