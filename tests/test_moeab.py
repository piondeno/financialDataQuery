import pytest
import pandas as pd
from unittest import mock
from financial_data_query.sources.moeab import MoeaFetcher, REGION_NAMES
from financial_data_query.errors import FetchError


class TestMoeaFetcher:
    @pytest.fixture
    def fetcher(self):
        return MoeaFetcher()

    def test_source_name(self, fetcher):
        assert fetcher.source_name == "moea"

    def test_base_url(self, fetcher):
        assert "moea.gov.tw" in fetcher.base_url
        assert "InvestigateBA" in fetcher.base_url


class TestMoeaSymbolParsing:
    """Test commodity-only symbol parsing (not commodity_region)."""

    @pytest.fixture
    def fetcher(self):
        return MoeaFetcher()

    @pytest.mark.parametrize("commodity", [
        "化學品", "塑膠、橡膠及其製品", "紡織品", "基本金屬及其製品",
        "電子產品", "機械", "電機產品", "資訊與通信產品",
        "運輸工具及其設備", "光學器材", "礦產品", "其他",
    ])
    def test_parse_commodity_valid(self, fetcher, commodity):
        result = fetcher._parse_commodity(commodity)
        assert result == commodity

    def test_parse_commodity_invalid_raises(self, fetcher):
        with pytest.raises(FetchError, match="找不到商品代號"):
            fetcher._parse_commodity("不存在的商品")


def _write_grid_xlsx(path):
    """Write a minimal .xlsx replicating the MOEA 下載報表 grid layout."""
    commodities = ["化學品", "塑膠、橡膠及其製品", "紡織品", "基本金屬及其製品",
                   "電子產品", "機械", "電機產品", "資訊與通信產品",
                   "運輸工具及其設備", "光學器材", "礦產品", "其他"]
    grid = []
    grid.append(["外銷訂單金額_美元 (百萬美元)"] + [""] * 27)
    grid.append(["項目別", " ", "地區別總計"] + [""] * 12 + [""] * 13)
    grid.append([" ", " ", " "] + [""] * 12 + ["美國"] + [""] * 12)
    grid.append([" ", " ", "貨品類別總計"] + [""] * 12 + ["貨品類別總計"] + [""] * 12)
    grid.append([" ", " "] + [""] + commodities + ["貨品類別總計"] + commodities[:12])
    # NOTE: 地區別總計 block: subtotal at col2, items at cols 3..14
    #       美國 block: subtotal at col15, items at cols 16..27
    row1 = ["73年", "9月", "2506.95"] + ["35.13", "117.91"] + [""] * 10 + ["1227.79", "17.22", "57.8"] + [""] * 10
    row2 = [" ", "10月", "2568"] + ["35.97", "120.74"] + [""] * 10 + ["1271", "17.81", "59.78"] + [""] * 10
    row3 = ["74年", "1月", "2598.52"] + ["-", "132.55"] + [""] * 10 + ["1200", "0", "100"] + [""] * 10
    grid += [row1, row2, row3]
    grid.append(["\t\t"] * 28)  # trailing junk row
    pd.DataFrame(grid).to_excel(path, index=False, header=False)


class TestMoeaParseXlsGrid:
    """Test _parse_xls_grid against a synthetic grid fixture."""

    @pytest.fixture
    def fetcher(self):
        return MoeaFetcher()

    @pytest.fixture
    def grid_path(self, tmp_path):
        p = tmp_path / "InquireAdvance.xlsx"
        _write_grid_xlsx(str(p))
        return str(p)

    def test_parse_grid_columns(self, fetcher, grid_path):
        df = fetcher._parse_xls_grid(grid_path)
        assert "貨品類別總計_地區別總計" in df.columns
        assert "化學品_地區別總計" in df.columns
        assert "電子產品_美國" in df.columns
        assert "貨品類別總計_美國" in df.columns

    def test_parse_grid_dates(self, fetcher, grid_path):
        df = fetcher._parse_xls_grid(grid_path)
        assert len(df) == 3
        assert df.index[0] == pd.Timestamp("1984-09-30")
        assert df.index[1] == pd.Timestamp("1984-10-31")
        assert df.index[2] == pd.Timestamp("1985-01-31")
        assert df.index.is_monotonic_increasing

    def test_parse_grid_original_precision(self, fetcher, grid_path):
        # .xls values keep full decimals; "-" becomes None; "0" stays 0.0
        df = fetcher._parse_xls_grid(grid_path)
        assert df["貨品類別總計_地區別總計"].iloc[0] == 2506.95
        assert df["化學品_地區別總計"].iloc[0] == 35.13
        assert pd.isna(df["化學品_地區別總計"].iloc[2])
        assert df["化學品_美國"].iloc[2] == 0.0

    def test_parse_grid_index_name_none(self, fetcher, grid_path):
        # historical DataFrame contract: index stays unnamed
        df = fetcher._parse_xls_grid(grid_path)
        assert df.index.name is None

    def test_parse_grid_no_header_raises(self, fetcher, tmp_path):
        p = tmp_path / "bad.xlsx"
        pd.DataFrame([["x", "y"], ["1", "2"]]).to_excel(p, index=False, header=False)
        with pytest.raises(FetchError, match="項目別"):
            fetcher._parse_xls_grid(str(p))


class TestMoeaFreshness:
    def test_is_today_true_for_fresh_file(self, tmp_path):
        p = tmp_path / "moea.xls"
        p.write_bytes(b"x")
        assert MoeaFetcher._is_today(str(p)) is True

    def test_is_today_false_for_stale_file(self, tmp_path):
        import os, time as _t
        p = tmp_path / "moea.xls"
        p.write_bytes(b"x")
        old = _t.time() - 86400 * 2
        os.utime(p, (old, old))
        assert MoeaFetcher._is_today(str(p)) is False

    def test_is_today_false_for_missing_file(self, tmp_path):
        assert MoeaFetcher._is_today(str(tmp_path / "nope.xls")) is False


class TestMoeaGetFullDataFlow:
    @pytest.fixture(autouse=True)
    def _setup(self, tmp_path, monkeypatch):
        import financial_data_query.sources.moeab as moeab_module
        monkeypatch.setattr(moeab_module, "XLS_CACHE_DIR", str(tmp_path))
        self.cache_dir = str(tmp_path)
        MoeaFetcher._full_data_cache.clear()
        yield
        MoeaFetcher._full_data_cache.clear()

    def _parsed(self):
        return pd.DataFrame({"x": [1.0]}, index=pd.to_datetime(["1984-09-30"]))

    def test_downloads_when_no_local_file(self):
        fetcher = MoeaFetcher()

        def fake_download(dest):
            with open(dest, "wb") as f:
                f.write(b"xls")

        with mock.patch.object(fetcher, "_download_xls", side_effect=fake_download) as dl:
            with mock.patch.object(fetcher, "_parse_xls_grid", return_value=self._parsed()):
                fetcher._get_full_data()
        dl.assert_called_once()

    def test_deletes_stale_file_before_download(self):
        import os, time as _t
        fetcher = MoeaFetcher()
        path = fetcher._xls_path()
        with open(path, "wb") as f:
            f.write(b"stale")
        old = _t.time() - 86400 * 2
        os.utime(path, (old, old))
        seen = {}

        def fake_download(dest):
            seen["exists"] = os.path.exists(dest)
            with open(dest, "wb") as f:
                f.write(b"fresh")

        with mock.patch.object(fetcher, "_download_xls", side_effect=fake_download):
            with mock.patch.object(fetcher, "_parse_xls_grid", return_value=self._parsed()):
                fetcher._get_full_data()
        assert seen["exists"] is False

    def test_skips_download_when_fresh(self):
        fetcher = MoeaFetcher()
        with open(fetcher._xls_path(), "wb") as f:
            f.write(b"fresh")
        with mock.patch.object(fetcher, "_download_xls") as dl:
            with mock.patch.object(fetcher, "_parse_xls_grid", return_value=self._parsed()):
                fetcher._get_full_data()
        dl.assert_not_called()


class TestMoeaFetchFlow:
    """Test fetch() returns all regions as columns."""

    @pytest.fixture
    def mock_parsed_df(self):
        dates = pd.date_range("1984-09", periods=3, freq="ME")
        # NOTE (2026-08-03): Must include ALL regions from REGION_NAMES, including "地區別總計".
        # REGION_NAMES = ["地區別總計", "美國", "日本", "中國大陸及香港", "東協", "歐洲", "其他地區"]
        # The fetch() method checks region_cols = [f"{commodity}_{region}" for region in REGION_NAMES]
        # and raises FetchError if any are missing. Missing "地區別總計" caused 4 test failures.
        return pd.DataFrame({
            "化學品_地區別總計": [47.0, 49.0, 53.0],
            "化學品_美國": [17.0, 18.0, 20.0],
            "化學品_日本": [15.0, 16.0, 18.0],
            "化學品_中國大陸及香港": [10.0, 12.0, 14.0],
            "化學品_東協": [8.0, 9.0, 10.0],
            "化學品_歐洲": [5.0, 6.0, 7.0],
            "化學品_其他地區": [2.0, 3.0, 4.0],
        }, index=dates)

    @pytest.fixture(autouse=True)
    def _clear_cache(self, tmp_path, monkeypatch):
        """Clear class-level cache; isolate the daily .xls cache dir."""
        import financial_data_query.sources.moeab as moeab_module
        monkeypatch.setattr(moeab_module, "XLS_CACHE_DIR", str(tmp_path))
        MoeaFetcher._full_data_cache.clear()
        yield
        MoeaFetcher._full_data_cache.clear()

    def test_fetch_returns_all_regions_as_columns(self, mock_parsed_df):
        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_parsed_df):
            result = fetcher.fetch("化學品")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        for region in REGION_NAMES:
            assert region in result.columns
        assert "value" not in result.columns
        assert "化學品_美國" not in result.columns

    def test_fetch_columns_are_region_names(self, mock_parsed_df):
        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_parsed_df):
            result = fetcher.fetch("化學品")

        assert set(result.columns) == set(REGION_NAMES)

    def test_fetch_values_correctly_mapped(self, mock_parsed_df):
        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_parsed_df):
            result = fetcher.fetch("化學品")

        assert result.iloc[0]["美國"] == 17.0
        assert result.iloc[0]["日本"] == 15.0
        assert result.iloc[0]["中國大陸及香港"] == 10.0

    def test_fetch_with_date_range(self, mock_parsed_df):
        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_parsed_df):
            result = fetcher.fetch("化學品", start="1984-10-01")

        assert len(result) == 2
        assert result.index[0].month == 10
        for region in REGION_NAMES:
            assert region in result.columns

    def test_fetch_invalid_commodity_raises(self, mock_parsed_df):
        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_parsed_df):
            with pytest.raises(FetchError, match="找不到商品代號"):
                fetcher.fetch("不存在的商品")

    def test_fetch_no_data_raises(self):
        """Test with a truly empty DataFrame (no columns)."""
        empty_df = pd.DataFrame()
        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=empty_df):
            with pytest.raises(FetchError, match="無法取得"):
                fetcher.fetch("化學品")

    def test_fetch_missing_dependency_raises(self):
        import financial_data_query.sources.moeab as moeab_module

        original_has_deps = getattr(moeab_module, "_HAS_DEPS", True)
        try:
            moeab_module._HAS_DEPS = False
            fetcher = MoeaFetcher()
            with pytest.raises(FetchError, match="webdriver-manager"):
                fetcher.fetch("化學品")
        finally:
            moeab_module._HAS_DEPS = original_has_deps

    def test_fetch_closes_browser_on_error(self):
        mock_driver = mock.MagicMock()
        mock_driver.get.side_effect = Exception("Connection failed")
        mock_driver.quit = mock.MagicMock()

        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_create_driver", return_value=mock_driver):
            with pytest.raises(FetchError):
                fetcher.fetch("化學品")

        mock_driver.quit.assert_called_once()


class TestMoeaBatchFetch:
    """Test batch_fetch() for efficiency (single browser session)."""

    @pytest.fixture(autouse=True)
    def _clear_cache(self):
        """Clear class-level cache before each test."""
        MoeaFetcher._full_data_cache.clear()
        yield
        MoeaFetcher._full_data_cache.clear()

    def _create_batch_mock_df(self):
        """Create a DataFrame with multiple commodities' data across all regions."""
        dates = pd.date_range("1984-09", periods=3, freq="ME")
        columns = {}
        for comm in ["化學品", "電子產品"]:
            for region in REGION_NAMES:
                columns[f"{comm}_{region}"] = [i for i in range(5, 8)]
        return pd.DataFrame(columns, index=dates)

    def test_batch_fetch_returns_dict(self):
        mock_df = self._create_batch_mock_df()

        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_df):
            symbols = ["化學品", "電子產品"]
            results = fetcher.batch_fetch(symbols)

        assert isinstance(results, dict)
        assert len(results) == 2
        assert "化學品" in results
        assert "電子產品" in results

    def test_batch_each_commodity_has_region_columns(self):
        mock_df = self._create_batch_mock_df()

        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_df):
            symbols = ["化學品", "電子產品"]
            results = fetcher.batch_fetch(symbols)

        for s, df in results.items():
            assert isinstance(df, pd.DataFrame)
            assert "value" not in df.columns
            assert set(df.columns) == set(REGION_NAMES)
            assert len(df) == 3

    def test_batch_one_browser_session(self):
        mock_df = self._create_batch_mock_df()

        fetcher = MoeaFetcher()
        with mock.patch.object(fetcher, "_get_full_data", return_value=mock_df) as mock_get:
            symbols = ["化學品", "電子產品"]
            results = fetcher.batch_fetch(symbols)

        assert mock_get.call_count == 1


class TestMoeaRegistration:
    def test_moea_is_registered(self):
        from financial_data_query.registry import Registry
        assert Registry.is_registered("moea")

    def test_moea_fetcher_inherits_base(self):
        from financial_data_query.base import DataSourceFetcher
        fetcher = MoeaFetcher()
        assert isinstance(fetcher, DataSourceFetcher)


class TestMoeaIntegration:
    """Integration tests using the real query() API with mocked browser."""

    @pytest.fixture(autouse=True)
    def _clear_cache(self):
        """Clear class-level cache before each test."""
        MoeaFetcher._full_data_cache.clear()
        yield
        MoeaFetcher._full_data_cache.clear()

    @pytest.fixture
    def mock_df(self):
        dates = pd.date_range("1984-09", periods=3, freq="ME")
        columns = {}
        for comm in ["化學品", "電子產品"]:
            for region in REGION_NAMES:
                columns[f"{comm}_{region}"] = [i + j for i, j in zip([17.0, 18.0, 20.0], range(6))]
        return pd.DataFrame(columns, index=dates)

    def test_single_query_json_output(self, mock_df):
        with mock.patch.object(MoeaFetcher, "_get_full_data", return_value=mock_df):
            from financial_data_query import query
            result = query("moea", "化學品", output="json")

        assert isinstance(result, dict)
        assert "化學品" in result
        record = result["化學品"][0]
        assert "date" in record
        # NOTE (2026-08-03): MoeaFetcher has _default_unit = "usd".
        # query() appends unit suffix to column names: "美國" → "美國_usd".
        # This is intentional — LLM needs unit info to interpret values correctly.
        # Do NOT revert to checking "美國" without suffix.
        for region in REGION_NAMES:
            assert f"{region}_usd" in record

    def test_single_query_dataframe_output(self, mock_df):
        with mock.patch.object(MoeaFetcher, "_get_full_data", return_value=mock_df):
            from financial_data_query import query
            result = query("moea", "化學品", output="dataframe")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        # NOTE (2026-08-03): MoeaFetcher has _default_unit = "usd".
        # query() appends unit suffix to column names: "美國" → "美國_usd".
        # Do NOT revert to checking "美國" without suffix.
        for region in REGION_NAMES:
            assert f"{region}_usd" in result.columns
        assert "value" not in result.columns
        # NOTE (2026-08-03): query() ALWAYS adds "Symbol" column for dataframe output.
        # This is hardcoded in __init__.py: frame["Symbol"] = s
        # Do NOT assert "Symbol" not in result.columns — it will always fail.
        assert "Symbol" in result.columns

    def test_batch_query_json_output(self, mock_df):
        with mock.patch.object(MoeaFetcher, "_get_full_data", return_value=mock_df):
            from financial_data_query import query
            result = query("moea", ["化學品", "電子產品"], output="json")

        assert isinstance(result, dict)
        assert len(result) == 2
        for comm in ["化學品", "電子產品"]:
            assert comm in result
            record = result[comm][0]
            assert "date" in record
            # NOTE (2026-08-03): MoeaFetcher has _default_unit = "usd".
            # query() appends unit suffix: "美國" → "美國_usd". Do NOT revert.
            for region in REGION_NAMES:
                assert f"{region}_usd" in record

    def test_batch_query_dataframe_output(self, mock_df):
        with mock.patch.object(MoeaFetcher, "_get_full_data", return_value=mock_df):
            from financial_data_query import query
            result = query("moea", ["化學品"], output="dataframe")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        for region in REGION_NAMES:
            assert f"{region}_usd" in result.columns


class TestMoeaRegistrationInSourcesInit:
    def test_moea_in_list_sources(self):
        from financial_data_query import list_sources
        sources = list_sources()
        assert "moea" in sources
