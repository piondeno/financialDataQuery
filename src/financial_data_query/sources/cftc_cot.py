"""CFTC Commitments of Traders (COT) data source.

Uses the CFTC Public Reporting Environment (Socrata SODA2 API).
No API key required.

Dataset IDs:
  - Disaggregated Futures Only:  72hh-3qpy
  - Disaggregated Combined:      kh3c-gbw2
  - Legacy Futures Only:         6dca-aqww
  - Legacy Combined:             jun7-fc8e
  - TFF Futures Only:            gpe5-46if
  - TFF Combined:                yw9f-hn96

Usage:
    from financial_data_query import query
    result = query("cftc", "GOLD", start="2020-01-01")

    # Search for available contract names:
    from financial_data_query.sources.cftc_cot import search_contracts
    print(search_contracts("GOLD"))
"""

import requests
import pandas as pd
from financial_data_query.base import DataSourceFetcher
from financial_data_query.errors import FetchError

_API_BASE = "https://publicreporting.cftc.gov/resource"

# Dataset IDs by report type
_DATASETS = {
    "disagg_fut": "72hh-3qpy",
    "disagg_comb": "kh3c-gbw2",
    "legacy_fut": "6dca-aqww",
    "legacy_comb": "jun7-fc8e",
    "tff_fut": "gpe5-46if",
    "tff_comb": "yw9f-hn96",
}

# Default search order: try Disaggregated first, then TFF, then Legacy
_DEFAULT_SEARCH_ORDER = ["disagg_fut", "tff_fut", "legacy_fut"]

# Page size for Socrata API (max 50000, but we use 1000 per page)
_PAGE_SIZE = 1000

# --- Column mappings: API field → clean output name ---

# Disaggregated report columns
_DISAGG_COLUMNS = {
    "open_interest_all": "open_interest",
    "prod_merc_positions_long": "producer_long",
    "prod_merc_positions_short": "producer_short",
    "swap_positions_long_all": "swap_dealer_long",
    "swap__positions_short_all": "swap_dealer_short",
    "swap__positions_spread_all": "swap_dealer_spread",
    "m_money_positions_long_all": "managed_money_long",
    "m_money_positions_short_all": "managed_money_short",
    "m_money_positions_spread": "managed_money_spread",
    "other_rept_positions_long": "other_reportable_long",
    "other_rept_positions_short": "other_reportable_short",
    "other_rept_positions_spread": "other_reportable_spread",
    "nonrept_positions_long_all": "nonreportable_long",
    "nonrept_positions_short_all": "nonreportable_short",
}

# TFF report columns
_TFF_COLUMNS = {
    "open_interest_all": "open_interest",
    "dealer_positions_long_all": "dealer_intermediary_long",
    "dealer_positions_short_all": "dealer_intermediary_short",
    "dealer_positions_spread_all": "dealer_intermediary_spread",
    "asset_mgr_positions_long": "asset_manager_long",
    "asset_mgr_positions_short": "asset_manager_short",
    "asset_mgr_positions_spread": "asset_manager_spread",
    "lev_money_positions_long": "leveraged_funds_long",
    "lev_money_positions_short": "leveraged_funds_short",
    "lev_money_positions_spread": "leveraged_funds_spread",
    "other_rept_positions_long": "other_reportable_long",
    "other_rept_positions_short": "other_reportable_short",
    "other_rept_positions_spread": "other_reportable_spread",
    "nonrept_positions_long_all": "nonreportable_long",
    "nonrept_positions_short_all": "nonreportable_short",
}

# Legacy report columns
_LEGACY_COLUMNS = {
    "open_interest_all": "open_interest",
    "noncomm_positions_long_all": "noncommercial_long",
    "noncomm_positions_short_all": "noncommercial_short",
    "noncomm_postions_spread_all": "noncommercial_spread",
    "comm_positions_long_all": "commercial_long",
    "comm_positions_short_all": "commercial_short",
    "nonrept_positions_long_all": "nonreportable_long",
    "nonrept_positions_short_all": "nonreportable_short",
}

# Map dataset key → column mapping
_DATASET_COLUMN_MAPS = {
    "disagg_fut": _DISAGG_COLUMNS,
    "disagg_comb": _DISAGG_COLUMNS,
    "tff_fut": _TFF_COLUMNS,
    "tff_comb": _TFF_COLUMNS,
    "legacy_fut": _LEGACY_COLUMNS,
    "legacy_comb": _LEGACY_COLUMNS,
}

# Numeric columns (all position columns are numeric)
_NUMERIC_SUFFIXES = ("_long", "_short", "_spread", "open_interest")

# Module-level cache: keyed by (dataset_id, contract_name)
_cache: dict[tuple[str, str], pd.DataFrame] = {}


def _is_numeric_col(col: str) -> bool:
    """Check if a column name represents a numeric position field."""
    if col == "open_interest":
        return True
    return any(col.endswith(s) for s in ("_long", "_short", "_spread"))


class CftcCotFetcher(DataSourceFetcher):
    """CFTC Commitments of Traders (COT) positioning data.

    Symbol: contract_market_name as it appears in CFTC data, e.g.:
      - "GOLD", "SILVER", "CRUDE OIL", "NAT GAS"
      - "EURO FX", "JPY", "BRITISH POUND"
      - "S&P 500", "NASDAQ 100", "US T-BOND"
      - "CORN", "WHEAT", "SOYBEANS"

    The fetcher auto-detects which report type contains the contract:
      1. Disaggregated (commodities, energy, metals)
      2. TFF (financial futures: currencies, treasuries, equity indices)
      3. Legacy (fallback, all markets)

    Use `frequency` to force a specific report type:
      - "disagg_fut" / "disagg_comb" → Disaggregated
      - "tff_fut" / "tff_comb" → Traders in Financial Futures
      - "legacy_fut" / "legacy_comb" → Legacy

    Use `sub_field` to select a single column (e.g. "managed_money_long").
    """

    source_name = "cftc"

    _column_units = {
        "open_interest": "contracts",
        "producer_long": "contracts", "producer_short": "contracts",
        "swap_dealer_long": "contracts", "swap_dealer_short": "contracts",
        "swap_dealer_spread": "contracts",
        "managed_money_long": "contracts", "managed_money_short": "contracts",
        "managed_money_spread": "contracts",
        "other_reportable_long": "contracts", "other_reportable_short": "contracts",
        "other_reportable_spread": "contracts",
        "nonreportable_long": "contracts", "nonreportable_short": "contracts",
        "dealer_intermediary_long": "contracts", "dealer_intermediary_short": "contracts",
        "dealer_intermediary_spread": "contracts",
        "asset_manager_long": "contracts", "asset_manager_short": "contracts",
        "asset_manager_spread": "contracts",
        "leveraged_funds_long": "contracts", "leveraged_funds_short": "contracts",
        "leveraged_funds_spread": "contracts",
        "noncommercial_long": "contracts", "noncommercial_short": "contracts",
        "noncommercial_spread": "contracts",
        "commercial_long": "contracts", "commercial_short": "contracts",
    }

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        raw = symbol.strip()
        # CFTC 的 contract_market_name 多為全大寫，但部分新名稱含混合大小寫
        # （如 'NASDAQ-100 Consolidated'），而 Socrata 的 $where 精確匹配區分大小寫。
        # 先以原字串查，找不到再退回大寫（維持舊行為相容）。
        candidates = [raw] if raw.isupper() else [raw, raw.upper()]

        # Determine which datasets to search
        if frequency and frequency in _DATASETS:
            search_order = [frequency]
        else:
            search_order = _DEFAULT_SEARCH_ORDER

        last_error = None
        for contract in candidates:
            for dataset_key in search_order:
                try:
                    df = self._fetch_from_dataset(dataset_key, contract, start, end)
                    if df is not None and not df.empty:
                        return df
                except FetchError as e:
                    last_error = e
                    continue

        raise FetchError(
            f"找不到合約「{symbol}」的 COT 資料。"
            f"請確認 contract_market_name 是否正確（大寫英文）。"
            f"最後錯誤: {last_error}"
        )

    def _fetch_from_dataset(
        self,
        dataset_key: str,
        contract: str,
        start: str | None,
        end: str | None,
    ) -> pd.DataFrame | None:
        """Fetch data from a specific dataset. Returns None if contract not found."""
        global _cache
        cache_key = (dataset_key, contract)

        if cache_key in _cache:
            df = _cache[cache_key]
            return self._apply_date_filter(df, start, end)

        dataset_id = _DATASETS[dataset_key]
        col_map = _DATASET_COLUMN_MAPS[dataset_key]

        # Build Socrata query
        all_records = self._fetch_all_records(dataset_id, contract)

        if not all_records:
            return None

        # Parse into DataFrame
        df = self._parse_records(all_records, col_map)

        if df.empty:
            return None

        _cache[cache_key] = df
        return self._apply_date_filter(df, start, end)

    def _fetch_all_records(self, dataset_id: str, contract: str) -> list[dict]:
        """Fetch all records for a contract from a dataset, handling pagination."""
        all_records = []
        offset = 0

        while True:
            # Build $where clause
            where = f"contract_market_name='{contract}'"

            params = {
                "$limit": str(_PAGE_SIZE),
                "$offset": str(offset),
                "$where": where,
                "$order": "report_date_as_yyyy_mm_dd ASC",
            }

            url = f"{_API_BASE}/{dataset_id}.json"
            resp = requests.get(url, params=params, timeout=60)

            if resp.status_code == 400:
                # Bad query - contract might not exist in this dataset
                return []
            if resp.status_code != 200:
                raise FetchError(
                    f"CFTC API 錯誤 ({resp.status_code}): {resp.text[:200]}"
                )

            records = resp.json()

            if not records:
                break

            all_records.extend(records)

            if len(records) < _PAGE_SIZE:
                break

            offset += _PAGE_SIZE

        return all_records

    @staticmethod
    def _parse_records(records: list[dict], col_map: dict[str, str]) -> pd.DataFrame:
        """Parse raw API records into a clean DataFrame with DatetimeIndex."""
        df = pd.DataFrame(records)

        if df.empty:
            return df

        # Select and rename columns
        available = {k: v for k, v in col_map.items() if k in df.columns}
        if not available:
            return pd.DataFrame()

        df = df[["report_date_as_yyyy_mm_dd"] + list(available.keys())].copy()
        df.rename(columns=available, inplace=True)

        # Parse date and set as index
        df["report_date_as_yyyy_mm_dd"] = pd.to_datetime(df["report_date_as_yyyy_mm_dd"])
        df.set_index("report_date_as_yyyy_mm_dd", inplace=True)
        df.index.name = "date"

        # Convert numeric columns
        for col in df.columns:
            if _is_numeric_col(col):
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # Sort by date
        df.sort_index(inplace=True)

        return df

    @staticmethod
    def _apply_date_filter(df: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
        """Filter DataFrame by date range."""
        if not (start or end):
            return df.copy()
        df = df.copy()
        if start:
            df = df[df.index >= pd.Timestamp(start)]
        if end:
            df = df[df.index <= pd.Timestamp(end)]
        return df


def search_contracts(keyword: str, dataset: str = "disagg_fut") -> list[dict]:
    """Search for available CFTC contract market names matching a keyword.

    Args:
        keyword: Search term (case-insensitive), e.g. "GOLD", "CRUDE", "EURO".
        dataset: Which dataset to search. Defaults to "disagg_fut".
                 Options: disagg_fut, disagg_comb, legacy_fut, legacy_comb, tff_fut, tff_comb.

    Returns:
        List of dicts with 'contract_market_name' and 'market_and_exchange_names'.
    """
    dataset_id = _DATASETS.get(dataset, _DATASETS["disagg_fut"])
    url = f"{_API_BASE}/{dataset_id}.json"

    params = {
        "$limit": "50",
        "$select": "contract_market_name,market_and_exchange_names",
        "$where": f"contract_market_name like '%{keyword}%'",
        "$order": "contract_market_name ASC",
    }

    resp = requests.get(url, params=params, timeout=30)
    if resp.status_code != 200:
        return []

    records = resp.json()
    # Deduplicate by contract_market_name
    seen = set()
    results = []
    for r in records:
        name = r.get("contract_market_name", "")
        if name and name not in seen:
            seen.add(name)
            results.append({
                "contract_market_name": name,
                "market_and_exchange_names": r.get("market_and_exchange_names", ""),
            })
    return results
