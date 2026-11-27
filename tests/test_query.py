import pytest
import pandas as pd
from financial_data_query import query, register_source, list_sources
from financial_data_query.base import DataSourceFetcher
from financial_data_query.errors import DataSourceNotFoundError


class DummyFetcher(DataSourceFetcher):
    source_name = "dummy"

    def fetch(self, symbol, start=None, end=None, sub_field=None, frequency=None):
        return pd.DataFrame(
            {"value": [42.0]},
            index=pd.to_datetime(["2024-01-01"]),
        )


def test_list_sources_includes_builtins():
    sources = list_sources()
    assert "yahoo" in sources
    assert "fred" in sources


def test_query_with_dummy_source():
    register_source(DummyFetcher)
    result = query("dummy", "TEST")
    assert isinstance(result, dict)
    assert "TEST" in result
    assert result["TEST"][0]["value"] == 42.0


def test_query_unregistered_source_raises():
    with pytest.raises(DataSourceNotFoundError):
        query("nonexistent_xyz", "TEST")
