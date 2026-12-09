"""Tests for the dqydj.com S&P 500 valuation source.

dqydj pages embed the full history as a plain HTML <table> inside a
<details> accordion; the chart SVG is rendered client-side and carries no
data. These tests use a synthetic page that mimics that markup.
"""
import numpy as np
import pandas as pd
import pytest

from financial_data_query.sources.dqydj import (
    DqydjFetcher,
    _parse_month,
    _to_float,
    _SYMBOL_MAP,
    _AUX_COLUMNS,
)
from financial_data_query.errors import FetchError


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------

def test_parse_month_reads_mm_yyyy():
    assert _parse_month("01-1946") == pd.Timestamp(1946, 1, 1)
    assert _parse_month("11-2026") == pd.Timestamp(2026, 11, 1)
    assert _parse_month(" 12-2003 ") == pd.Timestamp(2003, 12, 1)


def test_parse_month_rejects_other_formats():
    assert pd.isna(_parse_month("2026-11-01"))
    assert pd.isna(_parse_month("not a date"))


def test_to_float_strips_currency_percent_and_signs():
    assert _to_float("$2,192.80") == 2192.80
    assert _to_float("5.86%") == 5.86
    assert _to_float("+7.20%") == 7.20
    assert _to_float("† 3.73") == 3.73
    assert _to_float("18.020000") == 18.02


def test_to_float_returns_nan_for_missing():
    assert np.isnan(_to_float("—"))
    assert np.isnan(_to_float(""))
    assert np.isnan(_to_float(None))


# ---------------------------------------------------------------------------
# Page table parsing
# ---------------------------------------------------------------------------

_PS_HTML = """
<html><body><center><form><div><table><tbody><tr><td><div><div>
<h2>Historical S&amp;P 500 Price to Revenue Ratio</h2>
<details><summary>Historical S&amp;P 500 PS Ratio by Month</summary>
<figure class="wp-block-table"><table class="has-fixed-layout sp500-ps-enhanced">
<thead>
<tr class="table-toolbar"><th colspan="4">Data last updated: Dec 9, 2026 Copy CSV</th></tr>
<tr><th>Month</th><th>Index Average</th><th>TTM Sales/Sh</th><th>Price/Sales</th></tr>
</thead>
<tbody>
<tr><td>01-1946</td><td>18.020000</td><td>$16.21</td><td>1.11</td></tr>
<tr><td>02-1946</td><td>18.070000</td><td>$16.61</td><td>1.09</td></tr>
<tr><td>11-2026</td><td>7390.204000</td><td>$2,192.80</td><td>3.37</td></tr>
</tbody></table></figure>
</details>
</div></div></td></tr></tbody></table></form></center></body></html>
"""

_YIELD_HTML = """
<html><body>
<table class="has-fixed-layout sp500-dividend-yield-enhanced">
<thead><tr><th>Month</th><th>Index Average</th><th>Dividend/Sh</th><th>Dividend Yield</th></tr></thead>
<tbody>
<tr><td>01-1871</td><td>4.440000</td><td>$0.26</td><td>5.86%</td></tr>
<tr><td>02-1871</td><td>4.510000</td><td>$0.26</td><td>5.77%</td></tr>
<tr><td>03-1871</td><td>4.480000</td><td>$0.26</td><td>5.80%</td></tr>
<tr><td>11-2026</td><td>7390.204000</td><td>$83.09</td><td>1.12%</td></tr>
</tbody></table>
</body></html>
"""


@pytest.fixture
def ps_fetcher(monkeypatch):
    f = DqydjFetcher()
    monkeypatch.setattr(f, "_load_page", lambda slug: _PS_HTML)
    return f


def test_parse_table_builds_sorted_datetime_index(ps_fetcher):
    df = ps_fetcher._load_table("sp-500-ps-ratio")
    assert isinstance(df.index, pd.DatetimeIndex)
    assert list(df.index) == [
        pd.Timestamp(1946, 1, 1),
        pd.Timestamp(1946, 2, 1),
        pd.Timestamp(2026, 11, 1),
    ]
    assert "value" in df.columns
    assert df.loc[pd.Timestamp(2026, 11, 1), "value"] == 3.37


def test_parse_table_exposes_auxiliary_columns(ps_fetcher):
    df = ps_fetcher._load_table("sp-500-ps-ratio")
    assert df.loc[pd.Timestamp(1946, 1, 1), "index_average"] == 18.02
    assert df.loc[pd.Timestamp(2026, 11, 1), "sales_per_share"] == 2192.80


def test_fetch_returns_value_column(ps_fetcher):
    result = ps_fetcher.fetch("sp500_ps")
    assert "value" in result.columns
    assert result.loc[pd.Timestamp(1946, 1, 1), "value"] == 1.11
    assert result["value"].notna().all()


def test_fetch_percent_symbol_returns_numeric(ps_fetcher, monkeypatch):
    monkeypatch.setattr(ps_fetcher, "_load_page", lambda slug: _YIELD_HTML)
    result = ps_fetcher.fetch("sp500_div_yield")
    assert result.loc[pd.Timestamp(1871, 1, 1), "value"] == 5.86
    assert result["value"].dtype == "float64"


def test_fetch_invalid_symbol_raises(ps_fetcher):
    with pytest.raises(FetchError, match="Invalid symbol"):
        ps_fetcher.fetch("sp500_pb")


# ---------------------------------------------------------------------------
# Symbol map
# ---------------------------------------------------------------------------

def test_symbol_map_is_consistent():
    assert len(set(_SYMBOL_MAP.values())) == len(_SYMBOL_MAP)
    assert _SYMBOL_MAP["sp500_ps"] == ("sp-500-ps-ratio", "Price/Sales")
    assert _SYMBOL_MAP["sp500_pe"] == ("sp-500-pe-ratio", "Price/Earnings")
    assert _SYMBOL_MAP["sp500_div_yield"] == ("sp-500-dividend-yield", "Dividend Yield")


def test_every_symbol_declares_units():
    units = DqydjFetcher._symbol_unit_map
    assert set(units) == set(_SYMBOL_MAP)
    for symbol, unit in units.items():
        assert isinstance(unit, dict)
        assert "value" in unit


def test_auxiliary_column_names_are_snake_case():
    for symbol, aux in _AUX_COLUMNS.items():
        assert symbol in _SYMBOL_MAP
        for internal, header in aux.items():
            assert internal.islower() and " " not in internal
