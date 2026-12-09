from abc import ABC, abstractmethod
import time
import os
from datetime import date
import pandas as pd
from financial_data_query.constants import DATE_FORMAT, XLS_CACHE_DIR
from financial_data_query.errors import FetchError


def _filter_by_date(df: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
    """Filter DataFrame by date range. Shared across all fetchers."""
    if not (start or end):
        return df
    if not isinstance(df.index, pd.DatetimeIndex):
        df = df.copy()
        df.index = pd.to_datetime(df.index, errors="coerce")
    if getattr(df.index, "tz", None) is not None:
        df = df.copy()
        df.index = df.index.tz_localize(None)
    if start:
        df = df[df.index >= pd.Timestamp(start)]
    if end:
        df = df[df.index <= pd.Timestamp(end)]
    return df


def _retry_fetch(fetch_func, max_retries=3):
    """Retry a fetch function with exponential backoff. Shared across all fetchers."""
    last_exc = None
    for attempt in range(max_retries):
        if attempt > 0:
            time.sleep(min(attempt * 2, 10))
        try:
            return fetch_func()
        except Exception as e:
            last_exc = e
    raise FetchError(f"Failed after {max_retries} retries: {last_exc}") from last_exc


def _cleanup_file(path: str) -> None:
    """Safely delete a temporary file. Shared across all fetchers."""
    try:
        os.unlink(path)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Daily file-download cache (shared by sources that fetch a data file)
#
# A source that obtains its data by downloading a file (xlsx/xls/csv) should
# cache that file on disk for one day: re-download only when the cached file
# is missing or was not written today. /tmp is cleared on reboot; the mtime
# freshness check additionally guarantees daily freshness without rebooting.
# ---------------------------------------------------------------------------

def daily_cache_path(name: str) -> str:
    """Path for a per-day cached download under the shared cache dir."""
    return os.path.join(XLS_CACHE_DIR, name)


def is_fresh_today(path: str) -> bool:
    """True if the file exists and was last modified today."""
    try:
        return date.fromtimestamp(os.path.getmtime(path)) == date.today()
    except OSError:
        return False


def ensure_daily_file(dest_path: str, fetch_bytes) -> str:
    """Return dest_path, re-downloading via fetch_bytes() unless fresh today.

    fetch_bytes: callable returning the raw bytes to write. The download is
    written atomically; a stale file is replaced. Returns the path to use.
    """
    if is_fresh_today(dest_path):
        return dest_path
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    if os.path.exists(dest_path):
        os.remove(dest_path)
    data = fetch_bytes()
    tmp = f"{dest_path}.{int(time.time())}.part"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, dest_path)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return dest_path


def validate_symbol(symbol: str, symbol_map: dict, source_name: str) -> None:
    """Validate that a symbol exists in the symbol map. Raise FetchError if not."""
    if symbol not in symbol_map:
        raise FetchError(
            f"Invalid symbol '{symbol}' for {source_name}. "
            f"Must be one of: {', '.join(sorted(symbol_map.keys()))}"
        )


class DataSourceFetcher(ABC):
    """Abstract base class for all data source fetchers.

    === Unit Suffix System (LLM 友善輸出) ===
    為避免 LLM 因缺乏單位資訊而誤解數值，可在 subclass 定義以下 class attribute 之一，
    系統將在 JSON/DataFrame 輸出時自動在欄位名稱附加單位 suffix:

    1. _default_unit: str
       所有欄位共用同一個單位。適用於整個 source 的數值單位一致的情況。
       e.g.  _default_unit = "index_pts"   → "value" → "value_index_pts"

    2. _column_units: dict[str, str]
       各欄位有不同的單位。key 為欄位名稱 (建議 lowercase)，value 為單位 suffix。
       e.g.  _column_units = {"close": "usd", "volume": "shares"}
             → "Close" → "Close_usd", "Volume" → "Volume_shares"

    3. _symbol_unit_map: dict[str, str | dict]
       不同 symbol 回傳不同單位。value 可為 str (全部欄位) 或 dict (各欄位不同)。
       e.g.  _symbol_unit_map = {"gdp": "usd_billion", "unrate": "pct"}
             → query("fred", "gdp")  → "value" → "value_usd_billion"
             → query("fred", "unrate") → "value" → "value_pct"

    三者可並存，優先級: _symbol_unit_map > _column_units > _default_unit
    詳見 __init__.py 的 _resolve_unit_info()。
    """

    source_name: str = ""

    @abstractmethod
    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        """Fetch data and return as a DataFrame with DatetimeIndex."""
        ...

    def batch_fetch(
        self,
        symbols: list[str],
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> dict[str, pd.DataFrame]:
        """Fetch data for multiple symbols, returning a dict mapping symbol to DataFrame.

        Default implementation calls fetch() for each symbol sequentially.
        Subclasses may override to optimize (e.g., shared browser session).
        """
        results = {}
        for symbol in symbols:
            results[symbol] = self.fetch(
                symbol, start=start, end=end, sub_field=sub_field, frequency=frequency
            )
        return results

    def validate_config(self) -> bool:
        """Return True if required configuration is available."""
        return True
