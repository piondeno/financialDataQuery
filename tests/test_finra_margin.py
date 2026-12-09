import os
import pandas as pd
import pytest
from unittest import mock
import financial_data_query.base as base_module
from financial_data_query.sources.finra_margin import FinraMarginFetcher
from financial_data_query.errors import FetchError


class TestFinraMarginFetcher:
    @pytest.fixture
    def fetcher(self):
        return FinraMarginFetcher()

    def _create_mock_df(self):
        """Create a mock DataFrame matching _get_full_df's output format."""
        df = pd.DataFrame({
            "Year-Month": pd.to_datetime(["2024-01", "2024-02", "2024-03", "2024-04"])
            + pd.offsets.MonthEnd(0),
            "Debit Balances in Customers' Securities Margin Accounts": [1000, 1100, 1050, 1200],
            "Free Credit Balances in Customers' Cash Accounts": [500, 520, 480, 530],
            "Free Credit Balances in Customers' Securities Margin Accounts": [300, 310, 290, 320],
        })
        df.set_index("Year-Month", inplace=True)
        return df

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "finra_margin"

    def test_fetch_invalid_symbol_raises(self, fetcher):
        with pytest.raises(FetchError, match="Invalid symbol"):
            fetcher.fetch("invalid_symbol")

    def test_fetch_valid_symbol_returns_dataframe(self, fetcher):
        mock_df = self._create_mock_df()
        fetcher._full_df_cache = mock_df

        result = fetcher.fetch("debit_balances")

        assert isinstance(result, pd.DataFrame)
        assert "value" in result.columns
        assert len(result) == 4
        assert list(result["value"]) == [1000, 1100, 1050, 1200]
        assert isinstance(result.index, pd.DatetimeIndex)

    def test_fetch_free_credit_cash(self, fetcher):
        fetcher._full_df_cache = self._create_mock_df()
        result = fetcher.fetch("free_credit_cash")
        assert list(result["value"]) == [500, 520, 480, 530]

    def test_fetch_free_credit_margin(self, fetcher):
        fetcher._full_df_cache = self._create_mock_df()
        result = fetcher.fetch("free_credit_margin")
        assert list(result["value"]) == [300, 310, 290, 320]

    def test_fetch_ignores_date_filter(self, fetcher):
        """FINRA returns full data regardless of start/end (fetches_full_data=True)."""
        fetcher._full_df_cache = self._create_mock_df()
        result = fetcher.fetch("debit_balances", start="2024-02", end="2024-03")
        assert len(result) == 4
        assert list(result["value"]) == [1000, 1100, 1050, 1200]

    def test_download_failure_raises(self, fetcher):
        with mock.patch.object(fetcher, "_get_full_df", side_effect=FetchError("download failed")):
            with pytest.raises(FetchError):
                fetcher.fetch("debit_balances")


class TestFinraDailyCache:
    """The .xlsx is cached on disk for one day and reused without re-downloading."""

    @pytest.fixture
    def cache_dir(self, tmp_path, monkeypatch):
        monkeypatch.setattr(base_module, "XLS_CACHE_DIR", str(tmp_path))
        return tmp_path

    def _write_xlsx(self, path):
        df = pd.DataFrame({
            "Year-Month": ["2024-01", "2024-02"],
            "Debit Balances in Customers' Securities Margin Accounts": [1000, 1100],
            "Free Credit Balances in Customers' Cash Accounts": [500, 520],
            "Free Credit Balances in Customers' Securities Margin Accounts": [300, 310],
        })
        df.to_excel(path, sheet_name="Customer Margin Balances", index=False)

    def test_downloads_then_reuses_cache(self, cache_dir):
        fetcher = FinraMarginFetcher()
        # Produce payload bytes, then remove the file so the download runs.
        tmp = cache_dir / "_seed.xlsx"
        self._write_xlsx(str(tmp))
        payload = tmp.read_bytes()
        tmp.unlink()

        ctx = mock.MagicMock()
        ctx.__enter__.return_value.read.return_value = payload
        with mock.patch("urllib.request.urlopen", return_value=ctx) as m:
            df1 = fetcher._get_full_df()
            df2 = fetcher._get_full_df()  # served from in-memory cache

        assert m.call_count == 1
        assert (cache_dir / "finra_margin.xlsx").exists()
        assert len(df1) == 2 and len(df2) == 2

    def test_fresh_cache_file_is_used_without_download(self, cache_dir):
        dest = cache_dir / "finra_margin.xlsx"
        self._write_xlsx(dest)
        assert base_module.is_fresh_today(str(dest)) is True

        fetcher = FinraMarginFetcher()
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("should not download")):
            df = fetcher._get_full_df()
        assert len(df) == 2
