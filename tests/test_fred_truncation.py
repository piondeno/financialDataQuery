"""Tests for FRED response truncation guard (L1 write-side defense).

Regression: 2026-08-03 incident — a truncated FRED response (network cut) was
written to disk cache and served as complete data, producing charts with holes
and misaligned series (CPILFESL stopped at 2022-12, PCEPILFE missing
2023-01..2025-05). The FRED API meta `count` field is authoritative: if
len(observations) != count, the body was truncated and must NOT be cached.
"""
import pandas as pd
import pytest
from unittest import mock

from financial_data_query.sources.fred import FredFetcher
from financial_data_query.errors import FetchError


def _mock_response(n_expected: int, n_actual: int) -> dict:
    """Build a FRED-style response with the given count vs actual observations."""
    idx = pd.date_range("1973-01-01", periods=n_actual, freq="MS")
    observations = [
        {"date": d.strftime("%Y-%m-%d"), "value": str(i)}
        for i, d in enumerate(idx)
    ]
    return {
        "realtime_start": "2026-08-03",
        "realtime_end": "2026-08-03",
        "count": n_expected,
        "observations": observations,
    }


class TestFredTruncationGuard:
    @pytest.fixture
    def fetcher(self):
        return FredFetcher()

    def test_complete_response_ok(self, fetcher):
        """count == len(observations): normal full response is accepted."""
        resp = _mock_response(n_expected=642, n_actual=642)
        with mock.patch("financial_data_query.sources.fred.get_config", return_value="k"):
            with mock.patch("financial_data_query.sources.fred.requests.get") as m:
                m.return_value.status_code = 200
                m.return_value.json.return_value = resp
                df = fetcher.fetch("CPILFESL")
        assert len(df) == 642

    def test_truncated_response_raises(self, fetcher):
        """count=642 but only 600 observations received -> FetchError, never cached."""
        resp = _mock_response(n_expected=642, n_actual=600)
        with mock.patch("financial_data_query.sources.fred.get_config", return_value="k"):
            with mock.patch("financial_data_query.sources.fred.requests.get") as m:
                m.return_value.status_code = 200
                m.return_value.json.return_value = resp
                with pytest.raises(FetchError, match="截斷"):
                    fetcher.fetch("CPILFESL")

    def test_zero_count_raises(self, fetcher):
        """count == 0: series has no data -> error, empty result never cached."""
        with mock.patch("financial_data_query.sources.fred.get_config", return_value="k"):
            with mock.patch("financial_data_query.sources.fred.requests.get") as m:
                m.return_value.status_code = 200
                m.return_value.json.return_value = {"count": 0, "observations": []}
                with pytest.raises(FetchError):
                    fetcher.fetch("CPILFESL")

    def test_batch_fetch_truncated_symbol_yields_empty_df(self, fetcher):
        """batch_fetch swallows the FetchError (existing design) but returns an
        empty DataFrame, so no truncated data can reach the cache."""
        with mock.patch("financial_data_query.sources.fred.get_config", return_value="k"):
            with mock.patch("financial_data_query.sources.fred.requests.get") as m:
                m.return_value.status_code = 200
                m.return_value.json.return_value = _mock_response(n_expected=642, n_actual=600)
                result = fetcher.batch_fetch(["CPILFESL"])
        assert result["CPILFESL"].empty
