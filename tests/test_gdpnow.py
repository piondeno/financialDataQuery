import pandas as pd
import pytest
from datetime import datetime
from openpyxl import Workbook

from financial_data_query.sources.gdpnow import (
    GdpnowFetcher,
    _norm,
    _quarter_label,
    _SYMBOL_MAP,
)
from financial_data_query.errors import FetchError


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------

def test_norm_strips_numbering_and_baseyear():
    assert _norm("1-Personal consumption expenditures (PCE)") == "Personal consumption expenditures (PCE)"
    assert _norm("2-     PCE Goods**") == "PCE Goods"
    assert _norm("Net Exports (current, $Bil 2009)") == "Net Exports (current)"
    assert _norm("Change in net exports ($Bil 2017)") == "Change in net exports"
    assert _norm("    Change in inventory investment ($Bil 2017)") == "Change in inventory investment"


def test_quarter_label():
    assert _quarter_label(pd.Timestamp("2024-06-30")) == "2024Q2"
    assert _quarter_label(pd.Timestamp("2026-12-31")) == "2026Q4"


# ---------------------------------------------------------------------------
# Synthetic workbook: validate archives + history combination
# ---------------------------------------------------------------------------

def _build_workbook(path: str) -> None:
    wb = Workbook()

    # --- TrackingArchives: rows = (forecast_date, quarter), clean headers ---
    ws = wb.active
    ws.title = "TrackingArchives"
    ws.append([
        "Forecast Date", "Quarter being forecasted", "PCE",
        "Net Exports (current, $Bil 2009)", "GDP Nowcast",
        "Advance Estimate From BEA", "Data releases",
    ])
    ws.append([datetime(2024, 5, 1), datetime(2024, 6, 30), 2.1, -400.0, 2.5, 3.3, "Initial nowcast"])
    ws.append([datetime(2024, 5, 2), datetime(2024, 6, 30), 2.2, -401.0, 2.6, 3.3, "Retail trade"])

    # --- TrackingHistory: transposed, current quarter 2024Q3 ---
    hs = wb.create_sheet("TrackingHistory")
    hs.append([None, None, datetime(2024, 7, 30), datetime(2024, 8, 1)])
    hs.append(["Evolution of GDP nowcast and components for 2024q3", None])
    hs.append([None, "1-Personal consumption expenditures (PCE)", 3.0, 3.1])
    hs.append([None, "14-Imports", 5.0, 5.1])
    hs.append([None, "15-     Goods**", 6.0, 6.1])       # -> Goods imports
    hs.append([None, "17-Exports", 4.0, 4.1])
    hs.append([None, "18-     Goods**", 7.0, 7.1])       # -> Goods exports
    hs.append([None, "20-Net Exports (current, $Bil 2017)", -410.0, -411.0])
    hs.append([None, "GDP Nowcast", 2.8, 2.9])

    wb.save(path)


@pytest.fixture
def parsed(tmp_path):
    path = str(tmp_path / "gdp.xlsx")
    _build_workbook(path)
    f = GdpnowFetcher()
    archives = f._parse_archives(path)
    history = f._parse_history(path)
    combined = pd.concat([archives, history])
    combined = combined[~combined.index.duplicated(keep="last")]
    combined.sort_index(inplace=True)
    f._full_df_cache = combined
    return f


def test_archives_parsed(parsed):
    df = parsed._full_df_cache
    arch = df[df["quarter"] == "2024Q2"]
    assert len(arch) == 2
    assert arch.loc[pd.Timestamp("2024-05-01"), "GDP Nowcast"] == 2.5
    assert arch.loc[pd.Timestamp("2024-05-01"), "Data releases"] == "Initial nowcast"


def test_history_transposed_and_quartered(parsed):
    df = parsed._full_df_cache
    hist = df[df["quarter"] == "2024Q3"]
    assert len(hist) == 2
    # transposition: component rows became columns
    assert hist.loc[pd.Timestamp("2024-07-30"), "GDP Nowcast"] == 2.8
    assert hist.loc[pd.Timestamp("2024-08-01"), "PCE"] == 3.1
    # Goods/Services disambiguated by Imports/Exports section context
    assert hist.loc[pd.Timestamp("2024-07-30"), "Goods imports"] == 6.0
    assert hist.loc[pd.Timestamp("2024-07-30"), "Goods exports"] == 7.0
    # base-year suffix stripped so both sheets share one column
    assert "Net Exports (current)" in df.columns


def test_fetch_returns_quarter_and_value(parsed):
    result = parsed.fetch("gdp_nowcast")
    assert list(result.columns) == ["quarter", "value"]
    assert isinstance(result.index, pd.DatetimeIndex)
    # spans both archives and current quarter
    assert set(result["quarter"]) == {"2024Q2", "2024Q3"}
    assert result.loc[pd.Timestamp("2024-08-01"), "value"] == 2.9


def test_fetch_drops_missing_values(parsed):
    # Advance Estimate From BEA only exists for completed quarters
    result = parsed.fetch("bea_advance_estimate")
    assert set(result["quarter"]) == {"2024Q2"}
    assert result["value"].notna().all()


def test_fetch_invalid_symbol_raises(parsed):
    with pytest.raises(FetchError, match="Invalid symbol"):
        parsed.fetch("not_a_component")


def test_symbol_map_is_consistent():
    # every symbol maps to a distinct canonical column
    assert len(set(_SYMBOL_MAP.values())) == len(_SYMBOL_MAP)
    assert _SYMBOL_MAP["gdp_nowcast"] == "GDP Nowcast"
    assert _SYMBOL_MAP["services_exports"] == "Services exports"
    assert _SYMBOL_MAP["business_fixed_investment"] == "Business Fixed Investment"
