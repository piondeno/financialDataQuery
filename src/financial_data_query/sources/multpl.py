"""Multpl-compatible market valuation data via Shiller ie_data.xls.

Data source: https://shillerdata.com/ (GoDaddy-hosted Shiller spreadsheet)
Provides S&P 500 PE, Shiller PE (CAPE), dividend yield, earnings yield,
historical prices, and earnings growth — all computed from the raw
Shiller monthly dataset (1871–present).
"""

import pandas as pd
import requests
import xlrd

from financial_data_query.base import (
    DataSourceFetcher,
    validate_symbol,
    daily_cache_path,
    ensure_daily_file,
)
from financial_data_query.errors import FetchError

_XLS_URL = (
    "https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53"
    "/downloads/249997aa-1eef-4237-93ec-2d319f7881ab/ie_data.xls"
)

# Shiller column indices (0-based) in the "Data" sheet
_COL_P = 1       # S&P Composite price (nominal)
_COL_D = 2       # Dividend (trailing 12-month sum)
_COL_E = 3       # Earnings (trailing 12-month sum)
_COL_CPI = 4     # Consumer Price Index
_COL_CAPE = 12   # Cyclically Adjusted PE (Shiller PE)

_SYMBOL_MAP = {
    "sp500_ps": "price_to_sales",
    "sp500_div_yield": "div_yield",
    "sp500_pe": "pe_ratio",
    "shiller_pe": "cape",
    "sp500_earn_yield": "earn_yield",
    "sp500_price": "price",
    "sp500_earn_growth": "earn_growth",
}


def _parse_shiller_sheet(raw: bytes) -> pd.DataFrame:
    """Parse the Shiller ie_data.xls 'Data' sheet into a DataFrame.

    Returns a DataFrame with DatetimeIndex and raw Shiller columns
    (P, D, E, CPI, CAPE, …) as float columns keyed by column index.
    """
    wb = xlrd.open_workbook(file_contents=raw)
    sh = wb.sheet_by_name("Data")

    # Data starts at row 8 (0-indexed); header rows are 0-7.
    # Column 0 is a decimal date: YYYY.MM  (e.g. 1871.01 = Jan 1871,
    # 2025.1 = Oct 2025, 2025.11 = Nov 2025).
    rows: list[dict] = []
    for r in range(8, sh.nrows):
        date_val = sh.cell_value(r, 0)
        if not isinstance(date_val, float):
            continue
        year = int(date_val)
        month = round((date_val - year) * 100)
        if not (1 <= month <= 12) or year < 1800:
            continue

        rec: dict = {"date": pd.Timestamp(year=year, month=month, day=1)}
        for c in range(1, sh.ncols):
            v = sh.cell_value(r, c)
            if v == "" or v == "NA":
                rec[c] = float("nan")
            else:
                try:
                    rec[c] = float(v)
                except (ValueError, TypeError):
                    rec[c] = float("nan")
        rows.append(rec)

    if not rows:
        raise FetchError("No data rows found in Shiller spreadsheet")

    df = pd.DataFrame(rows).set_index("date").sort_index()
    return df


class MultplFetcher(DataSourceFetcher):
    """S&P 500 valuation data computed from the Shiller ie_data.xls dataset.

    Provides the same symbol interface as the former multpl.com scraper.
    The underlying spreadsheet is downloaded once per process and cached
    at class level; the query system's disk cache handles persistence.
    """

    source_name = "multpl"
    _symbol_unit_map = {
        "sp500_pe": "ratio", "shiller_pe": "ratio", "sp500_ps": "ratio",
        "sp500_div_yield": "pct", "sp500_earn_yield": "pct",
        "sp500_price": "usd", "sp500_earn_growth": "pct",
    }
    _fetches_full_data = True

    _shiller_cache: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load(self) -> pd.DataFrame:
        """Download + parse the Shiller spreadsheet (cached per process)."""
        if MultplFetcher._shiller_cache is not None:
            return MultplFetcher._shiller_cache

        dest = daily_cache_path("multpl.xls")

        def _fetch() -> bytes:
            resp = requests.get(_XLS_URL, timeout=30)
            resp.raise_for_status()
            return resp.content

        try:
            ensure_daily_file(dest, _fetch)
            with open(dest, "rb") as f:
                content = f.read()
        except requests.RequestException as exc:
            raise FetchError(
                f"Failed to download Shiller data: {exc}"
            ) from exc

        try:
            df = _parse_shiller_sheet(content)
        except FetchError:
            raise
        except Exception as exc:
            raise FetchError(
                f"Failed to parse Shiller spreadsheet: {exc}"
            ) from exc

        MultplFetcher._shiller_cache = df
        return df

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        validate_symbol(symbol, _SYMBOL_MAP, self.source_name)

        if symbol == "sp500_ps":
            raise FetchError(
                "sp500_ps (Price-to-Sales) is not available from the "
                "Shiller dataset. Consider using an alternative source."
            )

        raw = self._load()

        if symbol == "shiller_pe":
            value = raw[_COL_CAPE]

        elif symbol == "sp500_pe":
            value = raw[_COL_P] / raw[_COL_E]

        elif symbol == "sp500_div_yield":
            value = raw[_COL_D] / raw[_COL_P] * 100

        elif symbol == "sp500_earn_yield":
            value = raw[_COL_E] / raw[_COL_P] * 100

        elif symbol == "sp500_price":
            value = raw[_COL_P]

        elif symbol == "sp500_earn_growth":
            # YoY growth of trailing-12-month earnings, resampled to
            # quarter-end to match the original multpl quarterly output.
            yoy = (raw[_COL_E] / raw[_COL_E].shift(12) - 1) * 100
            value = yoy.resample("QE").last()

        else:
            raise FetchError(f"Unhandled symbol: {symbol}")

        df = pd.DataFrame({"value": value}).dropna(subset=["value"])
        return df
