import pytest
import pandas as pd
from unittest import mock
from financial_data_query.sources.investing import InvestingFetcher, _SYMBOL_MAP
from financial_data_query.errors import FetchError


@pytest.fixture
def fetcher():
    return InvestingFetcher()


class TestInvestingFetcher:
    def test_source_name(self, fetcher):
        assert fetcher.source_name == "investing"

    def test_fetches_full_data(self, fetcher):
        assert fetcher._fetches_full_data is True

    def test_symbol_map_contains_expected(self):
        expected = [
            "us_cds_5y", "uk_cds_5y", "germany_cds_5y", "france_cds_5y",
            "italy_cds_5y", "spain_cds_5y", "japan_cds_5y", "australia_cds_5y",
            "canada_cds_5y", "switzerland_cds_5y", "china_cds_5y", "india_cds_5y",
            "south_korea_cds_5y", "brazil_cds_5y", "mexico_cds_5y",
            "saudi_arabia_cds_5y", "turkey_cds_5y", "south_africa_cds_5y",
            "indonesia_cds_5y", "egypt_cds_5y", "israel_cds_5y",
            "bofa_cds_5y", "goldman_sachs_cds_5y", "morgan_stanley_cds_5y",
            "citigroup_cds_5y",
        ]
        for sym in expected:
            assert sym in _SYMBOL_MAP
        assert len(_SYMBOL_MAP) == 25

    def test_fetch_invalid_symbol_raises(self, fetcher):
        with pytest.raises(FetchError, match="Invalid symbol"):
            fetcher.fetch("nonexistent")

    def test_fetch_parses_response(self, fetcher):
        mock_response_data = {
            "data": [
                [1704067200000, 50.0, 51.0, 49.0, 50.5, 100, None],
                [1704153600000, 50.5, 52.0, 50.0, 51.0, 150, None],
            ],
            "events": None,
        }

        with mock.patch("financial_data_query.sources.investing._get_scraper") as mock_scraper:
            mock_scraper_instance = mock.MagicMock()
            mock_scraper.return_value = mock_scraper_instance
            mock_resp = mock.MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_response_data
            mock_scraper_instance.get.return_value = mock_resp

            result = fetcher.fetch("us_cds_5y")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2
        assert isinstance(result.index, pd.DatetimeIndex)
        assert "value" in result.columns
        assert result["value"].iloc[0] == 50.5
        assert result["value"].iloc[-1] == 51.0

    def test_fetch_empty_data_raises(self, fetcher):
        with mock.patch("financial_data_query.sources.investing._get_scraper") as mock_scraper:
            mock_scraper_instance = mock.MagicMock()
            mock_scraper.return_value = mock_scraper_instance
            mock_resp = mock.MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"data": []}
            mock_scraper_instance.get.return_value = mock_resp

            with pytest.raises(FetchError, match="Empty data"):
                fetcher.fetch("us_cds_5y")

    def test_fetch_api_error_raises(self, fetcher):
        with mock.patch("financial_data_query.sources.investing._get_scraper") as mock_scraper:
            mock_scraper_instance = mock.MagicMock()
            mock_scraper.return_value = mock_scraper_instance
            mock_resp = mock.MagicMock()
            mock_resp.status_code = 500
            mock_resp.raise_for_status.side_effect = Exception("500 Error")
            mock_scraper_instance.get.return_value = mock_resp

            with pytest.raises(FetchError, match="Failed to fetch investing.com data"):
                fetcher.fetch("us_cds_5y")

    def test_fetch_filters_by_date(self, fetcher):
        mock_response_data = {
            "data": [
                [1704067200000, 50.0, 51.0, 49.0, 50.5, 100, None],
                [1704153600000, 50.5, 52.0, 50.0, 51.0, 150, None],
            ],
        }

        with mock.patch("financial_data_query.sources.investing._get_scraper") as mock_scraper:
            mock_scraper_instance = mock.MagicMock()
            mock_scraper.return_value = mock_scraper_instance
            mock_resp = mock.MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_response_data
            mock_scraper_instance.get.return_value = mock_resp

            result = fetcher.fetch("us_cds_5y", start="2024-01-02")

        assert len(result) == 1
        assert result["value"].iloc[0] == 51.0

    def test_fetch_sub_field_open(self, fetcher):
        mock_response_data = {
            "data": [
                [1704067200000, 50.0, 51.0, 49.0, 50.5, 100, None],
            ],
        }

        with mock.patch("financial_data_query.sources.investing._get_scraper") as mock_scraper:
            mock_scraper_instance = mock.MagicMock()
            mock_scraper.return_value = mock_scraper_instance
            mock_resp = mock.MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_response_data
            mock_scraper_instance.get.return_value = mock_resp

            result = fetcher.fetch("us_cds_5y", sub_field="open")
        assert result["value"].iloc[0] == 50.0

    def test_fetch_with_frequency_weekly(self, fetcher):
        mock_response_data = {
            "data": [
                [1704067200000, 50.0, 51.0, 49.0, 50.5, 100, None],
            ],
        }

        with mock.patch("financial_data_query.sources.investing._get_scraper") as mock_scraper:
            mock_scraper_instance = mock.MagicMock()
            mock_scraper.return_value = mock_scraper_instance
            mock_resp = mock.MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_response_data
            mock_scraper_instance.get.return_value = mock_resp

            fetcher.fetch("us_cds_5y", frequency="weekly")
            _, kwargs = mock_scraper_instance.get.call_args
            assert kwargs["params"]["interval"] == "P1W"
            assert kwargs["params"]["period"] == "MAX"
