from datetime import timedelta
from datetime import date as _date
from datetime import datetime as _datetime
import os
import pandas as pd
from financial_data_query.config import load_env
from financial_data_query.registry import Registry
from financial_data_query.base import DataSourceFetcher, _filter_by_date
from financial_data_query.constants import (
    DATE_FORMAT,
    _DAILY_THRESHOLD_DAYS,
    _WEEKLY_THRESHOLD_DAYS,
)

load_env()

_FREQUENCY_AWARE_SOURCES = {"yahoo", "stooq"}


def _auto_frequency(
    source: str, start: str | None, end: str | None, frequency: str | None
) -> str | None:
    if frequency:
        return frequency
    if source not in _FREQUENCY_AWARE_SOURCES:
        return None
    if not start or not end:
        return "daily"

    try:
        delta = pd.Timestamp(end) - pd.Timestamp(start)
    except Exception:
        return "daily"

    days = delta.days
    if days <= _DAILY_THRESHOLD_DAYS:
        return "daily"
    elif days <= _WEEKLY_THRESHOLD_DAYS:
        return "weekly"
    else:
        return "monthly"


def _df_to_json(df: pd.DataFrame) -> list[dict]:
    """Convert a DataFrame to a list of dicts with lowercase keys."""
    reset = df.reset_index()
    reset.rename(columns={reset.columns[0]: "date"}, inplace=True)
    if len(reset.columns) == 2:
        reset.rename(columns={reset.columns[1]: "value"}, inplace=True)
    else:
        reset.columns = [c.lower() if isinstance(c, str) else str(c) for c in reset.columns]
    records = reset.to_dict(orient="records")
    for record in records:
        for k, v in record.items():
            if isinstance(v, pd.Timestamp):
                record[k] = v.strftime(DATE_FORMAT)
    return records


def _resolve_unit_info(fetcher, symbol: str) -> str | dict | None:
    """Resolve unit suffix info for a fetcher and symbol.

    LLM 使用此工具下載的資料時，因缺乏單位資訊（USD / % / bps 等），
    經常錯誤解讀數值。本機制在 JSON/DataFrame 輸出階段自動在
    欄位名稱附加單位 suffix，讓 LLM 可直接從欄位名辨識單位。

    Priority (高 → 低):
      1. _symbol_unit_map: 不同 symbol 不同單位 (e.g. fred: gdp→usd_billion, unrate→pct)
      2. _column_units:    各欄位不同單位 (e.g. yahoo: close→usd, volume→shares)
      3. _default_unit:    全部同單位 (e.g. eulerpool: index_pts)

    Returns:
        str: 所有欄位共用此 suffix (來自 _symbol_unit_map 字串值 或 _default_unit)
        dict[str, str]: 各欄位各自對應的 suffix (來自 _column_units 或 _symbol_unit_map dict 值)
        None: 無單位資訊，不做 suffix
    """
    result = {}

    col_units = getattr(fetcher, '_column_units', None)
    if isinstance(col_units, dict):
        result.update(col_units)

    symbol_map = getattr(fetcher, '_symbol_unit_map', None)
    if isinstance(symbol_map, dict) and symbol in symbol_map:
        unit = symbol_map[symbol]
        if isinstance(unit, str):
            return unit
        if isinstance(unit, dict):
            result.update(unit)

    default = getattr(fetcher, '_default_unit', None)
    if default is not None and not result:
        return default

    return result if result else None


def _apply_unit_suffix(records: list[dict], unit_info: str | dict | None) -> list[dict]:
    """After _df_to_json() 處理，在 JSON record 的欄位名稱附加單位 suffix。

    _df_to_json() 會將單一數值欄位重新命名為 "value"，多欄位則 lowercase。
    此 function 在那些處理之後才加 suffix，確保:
    - single-column: "value" → "value_usd_billion"
    - multi-column: "close" → "close_usd", "volume" → "volume_shares"

    注意: unit_info 為 str 時套用至所有非 date 欄位，為 dict 時只套用有對應 key 的欄位。
    date 欄位永遠不加 suffix。
    """
    if not unit_info:
        return records
    result = []
    for record in records:
        row = {"date": record["date"]}
        for key, value in record.items():
            if key == "date":
                continue
            suffix = unit_info if isinstance(unit_info, str) else unit_info.get(key)
            if suffix:
                row[f"{key}_{suffix}"] = value
            else:
                row[key] = value
        result.append(row)
    return result


def query(
    source: str,
    symbol: str | list[str],
    start: str | None = None,
    end: str | None = None,
    sub_field: str | None = None,
    frequency: str | None = None,
    output: str = "json",
    min_end_date: str | None = None,
) -> dict[str, list[dict]] | pd.DataFrame:
    """Query financial data from a registered source.

    Args:
        source: Data source name (e.g., 'yahoo', 'fred', 'stooq')
        symbol: Ticker/series identifier, or list of tickers for batch query
        start: Start date (YYYY-MM-DD), optional
        end: End date (YYYY-MM-DD), optional
        sub_field: Specific column to return, optional
        frequency: Data frequency, optional
        output: Output format - "json" (default) or "dataframe"
        min_end_date: (unused, retained for backward compatibility)

    Returns:
        JSON dict (default) or pandas DataFrame when output="dataframe"
    """
    _import_sources()
    fetcher = Registry.get(source)

    symbols = symbol if isinstance(symbol, list) else [symbol]
    results = _batch_query(
        fetcher, source, symbols, start, end, sub_field, frequency, output,
        is_single=(not isinstance(symbol, list)), min_end_date=min_end_date,
    )
    return results


def _apply_sub_field(df: pd.DataFrame, sub_field: str | None) -> pd.DataFrame:
    if not sub_field or sub_field not in df.columns:
        return df
    return df[[sub_field]]


def _batch_query(
    fetcher, source, symbols, start, end, sub_field, frequency, output,
    is_single=False, min_end_date=None,
):
    """Fetch data directly from the source without caching."""
    effective_freq = _auto_frequency(source, start, end, frequency)

    if not symbols:
        if output == "dataframe":
            return pd.DataFrame()
        return {}

    batch = fetcher.batch_fetch(
        symbols, start=start, end=end, sub_field=sub_field, frequency=effective_freq
    )

    results = {}
    for s, df in batch.items():
        filtered = _filter_by_date(df, start, end)
        if sub_field and len(filtered.columns) > 1:
            filtered = _apply_sub_field(filtered, sub_field)
        results[s] = filtered

    # Unit suffix output 階段
    if output == "json":
        json_result = {}
        for s, df in results.items():
            unit_info = _resolve_unit_info(fetcher, s)
            if sub_field and isinstance(unit_info, dict):
                sub_lower = sub_field.lower() if isinstance(sub_field, str) else str(sub_field)
                unit_val = unit_info.get(sub_lower)
                if unit_val:
                    unit_info = {"value": unit_val}
            records = _df_to_json(df)
            records = _apply_unit_suffix(records, unit_info)
            json_result[s] = records

        if is_single and len(symbols) == 1:
            return {symbols[0]: json_result[symbols[0]]}
        return json_result

    if output == "dataframe":
        frames = []
        for s, df in results.items():
            unit_info = _resolve_unit_info(fetcher, s)
            frame = df.copy()
            if unit_info:
                rename = {}
                if isinstance(unit_info, str):
                    for col in frame.columns:
                        rename[col] = f"{col}_{unit_info}"
                else:
                    unit_lower = {k.lower(): v for k, v in unit_info.items()}
                    for col in frame.columns:
                        col_lower = col.lower() if isinstance(col, str) else str(col)
                        suffix = unit_lower.get(col_lower)
                        if suffix:
                            rename[col] = f"{col}_{suffix}"
                if rename:
                    frame = frame.rename(columns=rename)
            frame["Symbol"] = s
            frames.append(frame)
        return pd.concat(frames)

    return results


def register_source(fetcher_cls: type[DataSourceFetcher]) -> None:
    """Register a custom data source fetcher class."""
    Registry.register(fetcher_cls)


def list_sources() -> list[str]:
    """List all registered data source names."""
    _import_sources()
    return Registry.list_sources()


# Known source modules and their fetcher class names.
# Format: source_name -> (module_path, class_name)
# New sources should be added here to enable auto-registration on first use.
_SOURCE_MODULES = {
    # Market data APIs
    "yahoo": ("financial_data_query.sources.yahoo", "YahooFetcher"),
    "fred": ("financial_data_query.sources.fred", "FredFetcher"),
    # Browser-based scrapers (require undetected-chromedriver)
    "stooq": ("financial_data_query.sources.stooq", "StooqFetcher"),
    # Taiwan NDC (browser-based)
    "tw_eco": ("financial_data_query.sources.tw_ndc", "TwEcoFetcher"),
    "tw_pmi": ("financial_data_query.sources.tw_ndc", "TwPmiFetcher"),
    # Taiwan MOEA export data (browser-based)
    "moea": ("financial_data_query.sources.moeab", "MoeaFetcher"),
    # Excel-based downloads
    "finra_margin": ("financial_data_query.sources.finra_margin", "FinraMarginFetcher"),
    "ici": ("financial_data_query.sources.ici", "IciFetcher"),
    # MacroMicro (browser-based, requires symbol URL registration first)
    "macroMicro": ("financial_data_query.sources.macroMicro", "MacroMicroFetcher"),
    # US Treasury API (paginated, full-data fetch)
    "usTreasuryApi": ("financial_data_query.sources.us_treasury", "UsTreasuryFetcher"),
    # Multpl (HTTP scraping)
    "multpl": ("financial_data_query.sources.multpl", "MultplFetcher"),
    # DQYDJ S&P 500 valuation ratios (HTML table scraping, 1-day disk cache)
    "dqydj": ("financial_data_query.sources.dqydj", "DqydjFetcher"),
    # AkShare (China market data)
    "akshare": ("financial_data_query.sources.akshare", "AkShareFetcher"),
    # Zillow real estate data
    "zillow": ("financial_data_query.sources.zillow", "ZillowFetcher"),
    # OptionCharts (options flow)
    "optioncharts": ("financial_data_query.sources.optioncharts", "OptionchartsFetcher"),
    # MQL5 economic calendar
    "mql5": ("financial_data_query.sources.mql5", "Mql5Fetcher"),
    # Eulerpool macroeconomic data (AES-GCM encrypted API)
    "eulerpool": ("financial_data_query.sources.eulerpool", "EulerpoolFetcher"),
    # Investing.com CDS data (Cloudflare-protected API)
    "investing": ("financial_data_query.sources.investing", "InvestingFetcher"),
    # Investing.com PMI data (Camofox browser + Highcharts SVG extraction)
    "investing_pmi": ("financial_data_query.sources.investing_pmi", "InvestingPmiFetcher"),
    # Japanese MOF International Transactions in Securities (Weekly)
    "jpInterTransactions": ("financial_data_query.sources.jp_inter_transactions", "JpInterTransactionsFetcher"),
    # CFTC Commitments of Traders (weekly futures positioning)
    "cftc": ("financial_data_query.sources.cftc_cot", "CftcCotFetcher"),
    # Macrotrends.net credit spreads (browser-based, Cloudflare)
    "macrotrends": ("financial_data_query.sources.macrotrends", "MacrotrendsFetcher"),
    # Atlanta Fed GDPNow nowcast history (Excel download, 1-day disk cache)
    "gdpnow": ("financial_data_query.sources.gdpnow", "GdpnowFetcher"),
    # CNN Fear & Greed Index (official dataviz JSON API)
    "fearGreedIndex": ("financial_data_query.sources.fear_greed_index", "FearGreedIndexFetcher"),
}


def _import_sources() -> None:
    from importlib import import_module
    for source_name, (module_name, class_name) in _SOURCE_MODULES.items():
        if source_name in Registry._fetchers:
            continue
        try:
            mod = import_module(module_name)
            fetcher_cls = getattr(mod, class_name)
            Registry.register(fetcher_cls)
        except (ImportError, AttributeError):
            pass
