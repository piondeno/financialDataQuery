"""S&P 500 valuation ratios from dqydj.com.

Data source: https://dqydj.com/sp-500-ps-ratio/ (and sibling pages).
dqydj publishes the full history as a plain HTML <table> inside a
<details> accordion on each page; the chart SVG is rendered client-side
and carries no data. Tables are scraped with pandas.read_html.

Unlike the Shiller dataset (see the ``multpl`` source), dqydj publishes
S&P 500 *sales* per share, so the price-to-sales ratio is available.
Monthly series run from 1946 (P/S) or 1871 (P/E, yields) to the current
month, and the pages are updated continuously.
"""

import io
import re

import pandas as pd
import requests

from financial_data_query.base import (
    DataSourceFetcher,
    validate_symbol,
    daily_cache_path,
    ensure_daily_file,
)
from financial_data_query.errors import FetchError

_BASE_URL = "https://dqydj.com/"

_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

# symbol -> (page slug, value column header)
_SYMBOL_MAP = {
    "sp500_ps": ("sp-500-ps-ratio", "Price/Sales"),
    "sp500_pe": ("sp-500-pe-ratio", "Price/Earnings"),
    "sp500_div_yield": ("sp-500-dividend-yield", "Dividend Yield"),
    "sp500_earn_yield": ("sp-500-earnings-yield", "Earnings Yield"),
    "sp500_ppe": ("sp-500-price-to-peak-earnings", "Price/Peak Earnings"),
    "sp500_peak_earn_yield": ("sp-500-peak-earnings-yield", "Peak Earnings Yield"),
}

# symbol -> {output column name: page table header} for the columns that sit
# next to the ratio in the same table.
_AUX_COLUMNS = {
    "sp500_ps": {
        "index_average": "Index Average",
        "sales_per_share": "TTM Sales/Sh",
    },
    "sp500_pe": {
        "index_average": "Index Average",
        "earnings_per_share": "Earnings/Sh",
    },
    "sp500_div_yield": {
        "index_average": "Index Average",
        "dividend_per_share": "Dividend/Sh",
    },
    "sp500_earn_yield": {
        "index_average": "Index Average",
        "earnings_per_share": "Earnings/Sh",
    },
    "sp500_ppe": {
        "index_average": "Index Average",
        "peak_earnings_per_share": "Peak Earnings/Share",
        "cpi_peak_earnings_per_share": "CPI Peak Earnings/Share",
        "cpi_ppe": "CPI PPE",
    },
    "sp500_peak_earn_yield": {
        "index_average": "Index Average",
        "peak_earnings_per_share": "Peak Earnings/Share",
        "cpi_peak_earnings_per_share": "CPI Peak Earnings/Share",
        "cpi_peak_earnings_yield": "CPI Peak Earnings Yield",
    },
}

_MONTH_RE = re.compile(r"^\s*(\d{1,2})-(\d{4})\s*$")

# Characters that dqydj wraps numbers in: $ , % + † (estimate) and NBSP.
_NON_NUMERIC_RE = re.compile(r"[^0-9eE+\-.]")


def _parse_month(value) -> pd.Timestamp:
    """Parse dqydj's ``MM-YYYY`` month labels into a month-start timestamp."""
    match = _MONTH_RE.match(str(value))
    if not match:
        return pd.NaT
    month, year = int(match.group(1)), int(match.group(2))
    if not 1 <= month <= 12:
        return pd.NaT
    return pd.Timestamp(year=year, month=month, day=1)


def _to_float(value) -> float:
    """Convert a scraped cell like ``$2,192.80`` or ``5.86%`` to a float."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return float("nan")
    cleaned = _NON_NUMERIC_RE.sub("", str(value).replace("\u00a0", " "))
    if not cleaned or cleaned in {"-", "+", ".", "e"}:
        return float("nan")
    try:
        return float(cleaned)
    except ValueError:
        return float("nan")


def _column_map_for_slug(slug: str) -> dict[str, str]:
    """Page table header -> output column name for one dqydj page."""
    for symbol, (page_slug, value_header) in _SYMBOL_MAP.items():
        if page_slug != slug:
            continue
        mapping = {value_header: "value"}
        mapping.update({header: name for name, header in _AUX_COLUMNS[symbol].items()})
        return mapping
    raise FetchError(f"Unknown dqydj page: {slug}")


class DqydjFetcher(DataSourceFetcher):
    """S&P 500 valuation ratios scraped from dqydj.com pages.

    Each page is downloaded once per day (disk cache) and parsed once per
    process; every symbol on that page reuses the parsed table.
    """

    source_name = "dqydj"
    _symbol_unit_map = {
        "sp500_ps": {"value": "ratio", "index_average": "index_pts", "sales_per_share": "usd"},
        "sp500_pe": {"value": "ratio", "index_average": "index_pts", "earnings_per_share": "usd"},
        "sp500_div_yield": {"value": "pct", "index_average": "index_pts", "dividend_per_share": "usd"},
        "sp500_earn_yield": {"value": "pct", "index_average": "index_pts", "earnings_per_share": "usd"},
        "sp500_ppe": {
            "value": "ratio", "index_average": "index_pts",
            "peak_earnings_per_share": "usd", "cpi_peak_earnings_per_share": "usd",
            "cpi_ppe": "ratio",
        },
        "sp500_peak_earn_yield": {
            "value": "pct", "index_average": "index_pts",
            "peak_earnings_per_share": "usd", "cpi_peak_earnings_per_share": "usd",
            "cpi_peak_earnings_yield": "pct",
        },
    }

    _page_cache: dict[str, pd.DataFrame] = {}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_page(self, slug: str) -> str:
        """Download one dqydj page (1-day disk cache) and return its HTML."""
        dest = daily_cache_path(f"dqydj_{slug}.html")

        def _fetch() -> bytes:
            resp = requests.get(
                f"{_BASE_URL}{slug}/", timeout=30, headers={"User-Agent": _USER_AGENT}
            )
            resp.raise_for_status()
            return resp.content

        try:
            ensure_daily_file(dest, _fetch)
            with open(dest, "rb") as f:
                return f.read().decode("utf-8", "replace")
        except requests.RequestException as exc:
            raise FetchError(f"Failed to download dqydj page '{slug}': {exc}") from exc

    def _load_table(self, slug: str) -> pd.DataFrame:
        """Parse the largest data table on a page into a DatetimeIndex frame."""
        if slug in DqydjFetcher._page_cache:
            return DqydjFetcher._page_cache[slug]

        html = self._load_page(slug)
        try:
            tables = pd.read_html(io.StringIO(html))
        except Exception as exc:
            raise FetchError(f"Failed to parse dqydj page '{slug}': {exc}") from exc

        tables = [t for t in tables if t.shape[0] > 3]
        if not tables:
            raise FetchError(
                f"No data table found on dqydj page '{slug}' "
                "(the page layout may have changed)."
            )
        raw = max(tables, key=lambda t: t.shape[0])

        # Multi-row headers come back as tuples; the real header is the last part.
        headers = [str(c[-1]) if isinstance(c, tuple) else str(c) for c in raw.columns]
        column_map = _column_map_for_slug(slug)

        dates = [_parse_month(v) for v in raw.iloc[:, 0]]
        if all(pd.isna(d) for d in dates):
            raise FetchError(
                f"Could not parse dates on dqydj page '{slug}' "
                "(expected MM-YYYY in the first column)."
            )

        out = pd.DataFrame(index=pd.DatetimeIndex(dates))
        for header, name in column_map.items():
            if header not in headers:
                raise FetchError(
                    f"Column '{header}' is missing from dqydj page '{slug}'."
                )
            series = raw.iloc[:, headers.index(header)]
            out[name] = [_to_float(v) for v in series]

        out = out[out.index.notna()].sort_index()
        DqydjFetcher._page_cache[slug] = out
        return out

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
        slug, _value_header = _SYMBOL_MAP[symbol]
        df = self._load_table(slug)
        return df.dropna(subset=["value"])
