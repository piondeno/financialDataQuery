import os
import time
import pytest
import pandas as pd
from unittest import mock
import financial_data_query.sources.tw_ndc as tw_ndc_module
from financial_data_query.sources.tw_ndc import NdcFetcher, TwEcoFetcher, TwPmiFetcher
from financial_data_query.errors import FetchError


class TestTwEcoFetcher:
    @pytest.fixture
    def fetcher(self):
        return TwEcoFetcher()

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "tw_eco"

    def test_base_url(self, fetcher):
        assert "eco" in fetcher.base_url


class TestTwPmiFetcher:
    @pytest.fixture
    def fetcher(self):
        return TwPmiFetcher()

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "tw_pmi"

    def test_base_url(self, fetcher):
        assert "PMI" in fetcher.base_url

    def test_overrides_interact_page(self, fetcher):
        # tw_pmi's page structure differs; it must NOT use the base class
        # (tw_eco-specific) _interact_page.
        assert TwPmiFetcher._interact_page is not NdcFetcher._interact_page


def _raw_export_df():
    """DataFrame shaped like pd.read_excel output of an NDC .xls export:
    empty first-column header, a NaN/原始數值 subheader row, month strings,
    comma-formatted numeric strings."""
    return pd.DataFrame({
        "Unnamed: 0": [None, None, "2020-01", "2022-06", "2024-12"],
        "擴散指數": ["原始數值", None, "45.0", "50.0", "55.0"],
        "景氣指標": ["原始數值", None, "100,100.5", "102.3", "104.5"],
    })


class TestNdcNormalize:
    @pytest.fixture
    def fetcher(self):
        return TwEcoFetcher()

    def test_normalize_basic(self, fetcher):
        df = fetcher._normalize(_raw_export_df())
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert isinstance(df.index, pd.DatetimeIndex)
        assert "擴散指數" in df.columns
        assert "景氣指標" in df.columns

    def test_normalize_month_end_index(self, fetcher):
        df = fetcher._normalize(_raw_export_df())
        assert df.index[0] == pd.Timestamp("2020-01-31")
        assert df.index[-1] == pd.Timestamp("2024-12-31")

    def test_normalize_stable_index_name(self, fetcher):
        # reset_index() consumers must always find the date column as "date",
        # regardless of the export's first-column header.
        df = fetcher._normalize(_raw_export_df())
        assert df.index.name == "date"
        assert "date" in df.reset_index().columns

    def test_normalize_strips_thousands_separators(self, fetcher):
        df = fetcher._normalize(_raw_export_df())
        assert df["景氣指標"].iloc[0] == 100100.5

    def test_normalize_drops_subheader_rows(self, fetcher):
        df = fetcher._normalize(_raw_export_df())
        assert "原始數值" not in df.values.astype(str)

    def test_normalize_empty_raises(self, fetcher):
        with pytest.raises(FetchError):
            fetcher._normalize(pd.DataFrame())

    def test_normalize_no_valid_rows_raises(self, fetcher):
        df = pd.DataFrame({"Unnamed: 0": [None, None], "擴散指數": ["原始數值", None]})
        with pytest.raises(FetchError):
            fetcher._normalize(df)


class TestNdcParseXls:
    @pytest.fixture
    def fetcher(self):
        return TwEcoFetcher()

    def test_parse_xls_reads_export(self, fetcher, tmp_path):
        # .xlsx fixture (calamine reads both .xls and .xlsx)
        path = tmp_path / "fixture.xlsx"
        _raw_export_df().to_excel(path, index=False)
        df = fetcher._parse_xls(str(path))
        assert len(df) == 3
        assert df["擴散指數"].iloc[1] == 50.0

    def test_parse_xls_missing_file_raises(self, fetcher, tmp_path):
        with pytest.raises(FetchError):
            fetcher._parse_xls(str(tmp_path / "nope.xls"))


class TestNdcFreshness:
    def test_is_today_true_for_fresh_file(self, tmp_path):
        p = tmp_path / "tw_eco.xls"
        p.write_bytes(b"x")
        assert NdcFetcher._is_today(str(p)) is True

    def test_is_today_false_for_stale_file(self, tmp_path):
        p = tmp_path / "tw_eco.xls"
        p.write_bytes(b"x")
        old = time.time() - 86400 * 2
        os.utime(p, (old, old))
        assert NdcFetcher._is_today(str(p)) is False

    def test_is_today_false_for_missing_file(self, tmp_path):
        assert NdcFetcher._is_today(str(tmp_path / "nope.xls")) is False


class TestNdcGetFullTableFlow:
    @pytest.fixture
    def fetcher(self, tmp_path, monkeypatch):
        monkeypatch.setattr(tw_ndc_module, "XLS_CACHE_DIR", str(tmp_path))
        fetcher = TwEcoFetcher()
        NdcFetcher._full_table_cache.clear()
        return fetcher

    def test_downloads_when_no_local_file(self, fetcher):
        parsed = pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["2024-01-31"]))

        def fake_download(dest):
            with open(dest, "wb") as f:
                f.write(b"xls")

        with mock.patch.object(fetcher, "_download_xls", side_effect=fake_download) as dl:
            with mock.patch.object(fetcher, "_parse_xls", return_value=parsed):
                df = fetcher._get_full_table()
        dl.assert_called_once()
        assert os.path.exists(fetcher._xls_path())
        assert df is parsed

    def test_deletes_stale_file_before_download(self, fetcher):
        path = fetcher._xls_path()
        with open(path, "wb") as f:
            f.write(b"stale")
        old = time.time() - 86400 * 2
        os.utime(path, (old, old))

        seen = {}

        def fake_download(dest):
            seen["exists_at_download_time"] = os.path.exists(dest)
            with open(dest, "wb") as f:
                f.write(b"fresh")

        parsed = pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["2024-01-31"]))
        with mock.patch.object(fetcher, "_download_xls", side_effect=fake_download):
            with mock.patch.object(fetcher, "_parse_xls", return_value=parsed):
                fetcher._get_full_table()
        assert seen["exists_at_download_time"] is False
        assert open(path, "rb").read() == b"fresh"

    def test_skips_download_when_fresh(self, fetcher):
        path = fetcher._xls_path()
        with open(path, "wb") as f:
            f.write(b"fresh")
        parsed = pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["2024-01-31"]))
        with mock.patch.object(fetcher, "_download_xls") as dl:
            with mock.patch.object(fetcher, "_parse_xls", return_value=parsed):
                fetcher._get_full_table()
        dl.assert_not_called()

    def test_in_memory_cache_avoids_reparse(self, fetcher):
        path = fetcher._xls_path()
        with open(path, "wb") as f:
            f.write(b"fresh")
        parsed = pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["2024-01-31"]))
        with mock.patch.object(fetcher, "_parse_xls", return_value=parsed) as parse:
            fetcher._get_full_table_cached()
            fetcher._get_full_table_cached()
        parse.assert_called_once()


class TestNdcMatchColumn:
    @pytest.fixture
    def fetcher(self):
        return TwEcoFetcher()

    def test_exact_match(self, fetcher):
        df = pd.DataFrame(columns=["擴散指數"])
        assert fetcher._match_column("擴散指數", df) == "擴散指數"

    def test_paren_suffix_prefix_match(self, fetcher):
        df = pd.DataFrame(columns=["客戶存貨(%)"])
        assert fetcher._match_column("客戶存貨", df) == "客戶存貨(%)"

    def test_no_match_returns_none(self, fetcher):
        df = pd.DataFrame(columns=["擴散指數"])
        assert fetcher._match_column("不存在", df) is None


class TestNdcRegistration:
    def test_tw_eco_is_registered(self):
        from financial_data_query.registry import Registry
        assert Registry.is_registered("tw_eco")

    def test_tw_pmi_is_registered(self):
        from financial_data_query.registry import Registry
        assert Registry.is_registered("tw_pmi")

    def test_tw_eco_fetcher_inherits_base(self):
        from financial_data_query.base import DataSourceFetcher
        fetcher = TwEcoFetcher()
        assert isinstance(fetcher, DataSourceFetcher)

    def test_tw_pmi_fetcher_inherits_base(self):
        from financial_data_query.base import DataSourceFetcher
        fetcher = TwPmiFetcher()
        assert isinstance(fetcher, DataSourceFetcher)


class TestNdcFetchFlow:
    @pytest.fixture
    def fetcher(self):
        fetcher = TwEcoFetcher()
        # Clear class-level cache to avoid interference between tests
        NdcFetcher._full_table_cache.clear()
        full = pd.DataFrame({
            "擴散指數": [45.0, 50.0, 55.0],
        }, index=pd.to_datetime(["2020-01-31", "2024-06-30", "2024-12-31"]))
        NdcFetcher._full_table_cache["tw_eco"] = full
        return fetcher

    def teardown_method(self):
        NdcFetcher._full_table_cache.clear()

    def test_fetch_returns_value_column(self, fetcher):
        result = fetcher.fetch("擴散指數")
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        assert "value" in result.columns

    def test_fetch_with_date_range(self, fetcher):
        result = fetcher.fetch("擴散指數", start="2024-01-01", end="2024-10-31")
        assert len(result) == 1
        assert result.index[0].month == 6

    def test_fetch_symbol_not_found_raises(self, fetcher):
        with pytest.raises(FetchError, match="找不到"):
            fetcher.fetch("不存在的指標")

    def test_batch_fetch_multiple_symbols(self, fetcher):
        results = fetcher.batch_fetch(["擴散指數"])
        assert set(results) == {"擴散指數"}
        assert len(results["擴散指數"]) == 3

    def test_fetch_missing_dependency_raises(self, fetcher):
        NdcFetcher._full_table_cache.clear()
        with mock.patch("financial_data_query.sources.tw_ndc._check_uc_installed",
                        side_effect=FetchError("undetected-chromedriver 未安裝")):
            with pytest.raises(FetchError, match="undetected-chromedriver"):
                fetcher.fetch("擴散指數")
