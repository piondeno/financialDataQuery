"""
Comprehensive test for ALL data sources using mocked fetchers.
Covers: single query, batch query, json/dataframe output.
"""
import pytest
import pandas as pd
from datetime import datetime

from financial_data_query import query, register_source
from financial_data_query.base import DataSourceFetcher
from financial_data_query.registry import Registry


# -- helpers ------------------------------------------------------------------

def _make_df(values, index=None):
    """Create a single-column DataFrame with 'value' column."""
    if index is None:
        index = pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01"])
    return pd.DataFrame({"value": values}, index=index)


# -- mock fetcher factories ---------------------------------------------------

def _mock_fetcher_factory(source_name, df=None, has_batch_fetch=False):
    """Create a mock fetcher class for a given source."""
    if df is None:
        df = _make_df([1.0, 2.0, 3.0])

    cls_attrs = {"source_name": source_name}

    def fetch(self, symbol, start=None, end=None, sub_field=None, frequency=None):
        result = df.copy()
        if start:
            result = result[result.index >= pd.Timestamp(start)]
        if end:
            result = result[result.index <= pd.Timestamp(end)]
        if result.empty:
            return pd.DataFrame()
        return result

    cls_attrs["fetch"] = fetch

    if has_batch_fetch:
        def batch_fetch(self, symbols, start=None, end=None, sub_field=None, frequency=None):
            results = {}
            for s in symbols:
                results[s] = df.copy()
            return results
        cls_attrs["batch_fetch"] = batch_fetch

    return type(f"Mock{source_name.capitalize()}Fetcher", (DataSourceFetcher,), cls_attrs)


# -- test parametrization -----------------------------------------------------

SOURCE_SPECS = [
    ("yahoo",        False),
    ("fred",         True),
    ("tw_eco",       True),
    ("tw_pmi",       True),
    ("moea",         True),
    ("finra_margin", False),
    ("ici",          False),
    ("macroMicro",   True),
    ("usTreasuryApi",False),
    ("multpl",       False),
    ("dqydj",        False),
    ("akshare",      True),
    ("zillow",       False),
    ("optioncharts", True),
]

# Module-level mock fetcher classes -- created once
_MOCK_FETCHERS = {}
for src_name, has_bf in SOURCE_SPECS:
    df = _make_df([1.0, 2.0, 3.0])
    _MOCK_FETCHERS[src_name] = _mock_fetcher_factory(
        src_name, df=df, has_batch_fetch=has_bf,
    )


@pytest.fixture(autouse=True)
def _mock_sources_fixture():
    """Register mock fetchers and prevent _import_sources from re-registering real sources."""
    import financial_data_query as fdq
    real_sources = ["yahoo", "fred", "stooq", "tw_eco", "tw_pmi", "moea",
                    "finra_margin", "ici", "macroMicro", "usTreasuryApi",
                    "multpl", "dqydj", "akshare", "zillow", "optioncharts"]
    for name in list(Registry.list_sources()):
        if name in real_sources:
            Registry._fetchers.pop(name, None)
    for src_name, cls in _MOCK_FETCHERS.items():
        register_source(cls)
    original_import = fdq._import_sources
    fdq._import_sources = lambda: None
    yield
    fdq._import_sources = original_import
    for name in list(Registry.list_sources()):
        if name in real_sources:
            Registry._fetchers.pop(name, None)
    fdq._import_sources()


# -- test groups --------------------------------------------------------------

class TestSingleQueryJson:
    @pytest.mark.parametrize("source_spec", SOURCE_SPECS,
                             ids=[s[0] for s in SOURCE_SPECS])
    def test_single_query_json(self, source_spec):
        source_name = source_spec[0]
        result = query(source_name, "TEST", output="json")
        assert isinstance(result, dict)
        assert "TEST" in result
        assert isinstance(result["TEST"], list)
        assert len(result["TEST"]) == 3
        assert "date" in result["TEST"][0]
        assert "value" in result["TEST"][0]


class TestSingleQueryDataframe:
    @pytest.mark.parametrize("source_spec", SOURCE_SPECS,
                             ids=[s[0] for s in SOURCE_SPECS])
    def test_single_query_dataframe(self, source_spec):
        source_name = source_spec[0]
        result = query(source_name, "TEST", output="dataframe")
        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3


class TestBatchQuery:
    @pytest.mark.parametrize("source_spec", SOURCE_SPECS,
                             ids=[s[0] for s in SOURCE_SPECS])
    def test_batch_query_json(self, source_spec):
        source_name = source_spec[0]
        result = query(source_name, ["A", "B"], output="json")
        assert isinstance(result, dict)
        assert "A" in result
        assert "B" in result
        assert len(result["A"]) == 3
        assert len(result["B"]) == 3

    @pytest.mark.parametrize("source_spec", SOURCE_SPECS,
                             ids=[s[0] for s in SOURCE_SPECS])
    def test_batch_query_dataframe(self, source_spec):
        source_name = source_spec[0]
        result = query(source_name, ["A", "B"], output="dataframe")
        assert isinstance(result, pd.DataFrame)
        assert len(result) >= 6


class TestDateFiltering:
    @pytest.mark.parametrize("source_spec", SOURCE_SPECS,
                             ids=[s[0] for s in SOURCE_SPECS])
    def test_single_query_with_date_range(self, source_spec):
        source_name = source_spec[0]
        result = query(
            source_name, "TEST",
            start="2024-01-15", end="2024-02-15",
            output="json",
        )
        assert isinstance(result, dict)
        assert "TEST" in result
        for record in result["TEST"]:
            dt = datetime.strptime(record["date"], "%Y-%m-%d")
            assert datetime(2024, 1, 15) <= dt <= datetime(2024, 2, 15)
