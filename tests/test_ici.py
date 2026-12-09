import os
import tempfile
from unittest.mock import MagicMock, patch
import pandas as pd
import pytest
import financial_data_query.base as base_module
from financial_data_query.sources.ici import IciFetcher
from financial_data_query.errors import FetchError


def _create_sample_mf_xls(path: str):
    """Create a minimal XLS file matching ICI mutual fund structure."""
    import xlwt
    wb = xlwt.Workbook()
    ws = wb.add_sheet("Weekly MF Flow Estimates")
    # Row 4: top-level headers
    ws.write(4, 0, "Date")
    ws.write(4, 1, "Total     long-term")
    ws.write(4, 3, "Equity")
    # Row 5: sub-headers
    ws.write(5, 3, "Total equity")
    ws.write(5, 4, "Domestic")
    # Row 6: leaf headers
    ws.write(6, 4, "Total domestic")
    # Data rows (monthly then weekly)
    ws.write(8, 0, "01/31/2024")
    ws.write(8, 1, -20567)
    ws.write(8, 3, -44924)
    ws.write(8, 4, -39251)
    ws.write(9, 0, "02/29/2024")
    ws.write(9, 1, -2979)
    ws.write(9, 3, -31769)
    ws.write(9, 4, -29152)
    wb.save(path)


def _mock_curl_download(xls_path: str) -> MagicMock:
    """Return a mocked curl_cffi response whose content is the sample XLS bytes."""
    with open(xls_path, "rb") as f:
        content = f.read()
    resp = MagicMock()
    resp.status_code = 200
    resp.content = content
    return resp


class TestIciFetcher:
    def setup_method(self):
        self.fetcher = IciFetcher()
        # Isolate the on-disk daily cache to a temp dir per test.
        self._cache_dir = tempfile.mkdtemp(prefix="ici_cache_")
        self._patcher = patch.object(base_module, "XLS_CACHE_DIR", self._cache_dir)
        self._patcher.start()
        # Clear class-level caches to avoid interference between tests
        IciFetcher._excel_cache.clear()
        IciFetcher._tmp_path_by_key.clear()

    def teardown_method(self):
        self._patcher.stop()
        import shutil
        shutil.rmtree(self._cache_dir, ignore_errors=True)
        IciFetcher._excel_cache.clear()
        IciFetcher._tmp_path_by_key.clear()

    def test_source_name(self):
        assert self.fetcher.source_name == "ici"

    @patch("financial_data_query.sources.ici.curl_requests.get")
    def test_fetch_mf_total_returns_dataframe(self, mock_get):
        xls_path = tempfile.mktemp(suffix=".xls")
        try:
            _create_sample_mf_xls(xls_path)
            mock_get.return_value = _mock_curl_download(xls_path)

            df = self.fetcher.fetch("mf_total")

            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2
            assert "value" in df.columns
            assert df.iloc[0]["value"] == -20567
            assert df.iloc[1]["value"] == -2979
        finally:
            if os.path.exists(xls_path):
                os.unlink(xls_path)

    def test_invalid_symbol_raises_error(self):
        with pytest.raises(FetchError, match="Invalid symbol"):
            self.fetcher.fetch("invalid_symbol")

    @patch("financial_data_query.sources.ici.curl_requests.get")
    def test_fetch_ignores_date_filter(self, mock_get):
        """ICI returns full data regardless of start/end (fetches_full_data=True)."""
        xls_path = tempfile.mktemp(suffix=".xls")
        try:
            _create_sample_mf_xls(xls_path)
            mock_get.return_value = _mock_curl_download(xls_path)

            # With start filter, still returns all data (ici ignores start/end)
            df = self.fetcher.fetch("mf_total", start="2024-02-01")

            assert len(df) == 2
            assert df.iloc[0]["value"] == -20567
            assert df.iloc[1]["value"] == -2979
        finally:
            if os.path.exists(xls_path):
                os.unlink(xls_path)

    @patch("financial_data_query.sources.ici.curl_requests.get")
    def test_daily_cache_is_written_and_kept(self, mock_get):
        xls_path = tempfile.mktemp(suffix=".xls")
        _create_sample_mf_xls(xls_path)
        mock_get.return_value = _mock_curl_download(xls_path)

        self.fetcher.fetch("mf_total")

        cached = self.fetcher._tmp_path_by_key["mf"]
        assert os.path.exists(cached)

        # cleanup() clears in-memory state but keeps the on-disk daily cache.
        self.fetcher.cleanup()
        assert "mf" not in self.fetcher._tmp_path_by_key
        assert os.path.exists(cached)

    @patch("financial_data_query.sources.ici.curl_requests.get")
    def test_fresh_cache_skips_download(self, mock_get):
        # Pre-seed a fresh cache file; the fetcher must not call the network.
        dest = os.path.join(self._cache_dir, "ici_mf.xls")
        _create_sample_mf_xls(dest)
        assert base_module.is_fresh_today(dest) is True

        df = self.fetcher.fetch("mf_total")
        mock_get.assert_not_called()
        assert len(df) == 2

    def test_batch_fetch_multiple_symbols(self):
        with patch("financial_data_query.sources.ici.curl_requests.get") as mock_get:
            xls_path = tempfile.mktemp(suffix=".xls")
            try:
                _create_sample_mf_xls(xls_path)
                mock_get.return_value = _mock_curl_download(xls_path)

                results = self.fetcher.batch_fetch(["mf_total", "mf_equity_total"])

                assert "mf_total" in results
                assert "mf_equity_total" in results
                assert isinstance(results["mf_total"], pd.DataFrame)
                assert isinstance(results["mf_equity_total"], pd.DataFrame)
            finally:
                if os.path.exists(xls_path):
                    os.unlink(xls_path)
