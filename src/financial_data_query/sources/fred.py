import json
import requests
import pandas as pd
from financial_data_query.base import DataSourceFetcher
from financial_data_query.config import get_config
from financial_data_query.errors import ConfigError, FetchError


_FRED_BASE_URL = "https://api.stlouisfed.org/fred/series/observations"


class FredFetcher(DataSourceFetcher):
    """FRED (Federal Reserve Economic Data) API.

    Requires FRED_API_KEY environment variable. Returns a single-column
    DataFrame with 'value' as the data column and DatetimeIndex.

    batch_fetch is overridden to return empty DataFrames for failed symbols
    instead of raising, so one bad symbol doesn't stop the batch.
    """

    source_name = "fred"
    # 不同 FRED series_id 有不同單位，用 _symbol_unit_map 分別定義
    _symbol_unit_map = {
        "gdp": "usd_billion", "gdpca": "pct", "gdpdef": "index_pts", "gdpnow": "pct",
        "unrate": "pct", "payems": "thousands",
        "fedfunds": "pct", "dprimer": "pct", "dff": "pct",
        "dgs10": "pct", "dgs2": "pct", "dgs3mo": "pct", "dgs1": "pct", "dgs30": "pct",
        "t5yie": "pct", "t10yie": "pct",
        "cpi": "index_pts", "cpilfesl": "index_pts", "cpiaucsl": "index_pts",
        "ppi": "index_pts",
        "sp500": "index_pts", "djia": "index_pts",
        "vix": "index_pts",
        "ahe": "usd", "awhman": "hours",
        "unemploy": "thousands", "clf16ov": "thousands", "emrat": "pct", "civpart": "pct",
        "m2sl": "usd_billion",
        "busloans": "usd_billion", "totci": "usd_billion",
        "invest": "usd_billion", "export": "usd_billion", "imports": "usd_billion",
        "umcsent": "index_pts", "cbbci": "index_pts",
        "houst": "thousands", "permits": "thousands", "csusphpi": "index_pts",
        "dtc1": "pct",
    }

    def validate_config(self) -> bool:
        return get_config("FRED_API_KEY") is not None

    def _fetch_raw(self, params: dict) -> dict:
        api_key = get_config("FRED_API_KEY")
        if not api_key:
            raise ConfigError("FRED_API_KEY is not set. Set it in your environment or .env file.")

        params["api_key"] = api_key
        params["file_type"] = "json"

        resp = requests.get(_FRED_BASE_URL, params=params, timeout=30)

        if resp.status_code != 200:
            raise FetchError(f"FRED API error ({resp.status_code}): {resp.text[:300]}")

        return resp.json()

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        params = {
            "series_id": symbol,
            "sort_order": "asc",
        }
        if start:
            params["observation_start"] = start
        if end:
            params["observation_end"] = end
        if frequency:
            params["frequency"] = frequency

        data = self._fetch_raw(params)
        observations = data.get("observations", [])
        count = data.get("count")

        # BUG FIX (2026-08-03): FRED 回應 meta 含權威的 `count`（符合過濾條件的觀測總數）。
        # 若回應 body 被截斷（網路中斷、伺服器不穩），len(observations) < count。
        # 把截斷回應寫入快取會永久污染磁碟快取：之後每次查詢都命中殘缺資料、永不回源補齊
        # （2026-08-03 實際事故：CPILFESL 只存到 2022-12、PCEPILFE 缺 2023-01~2025-05，
        # 導致報告圖表出現空洞與錯位）。
        # 因此：count 不一致時直接拋錯，讓呼叫端重試；只有完整回應才會進入快取。
        if count is not None and len(observations) != count:
            raise FetchError(
                f"FRED 回應截斷: series='{symbol}' 預期 {count} 筆觀測, 實際收到 {len(observations)} 筆"
            )

        if count == 0:
            raise FetchError(f"FRED series '{symbol}' 沒有資料 (count=0)")

        if not observations:
            raise FetchError(f"No data returned for FRED series '{symbol}'")

        df = pd.DataFrame(observations, columns=["date", "value"])
        df["date"] = pd.to_datetime(df["date"])
        df.set_index("date", inplace=True)
        df["value"] = pd.to_numeric(df["value"], errors="coerce")

        return df

    def batch_fetch(
        self,
        symbols: list[str],
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> dict[str, pd.DataFrame]:
        results = {}
        for symbol in symbols:
            try:
                results[symbol] = self.fetch(symbol, start, end, sub_field, frequency)
            except Exception as e:
                import warnings
                warnings.warn(f"Failed to fetch FRED series '{symbol}': {e}")
                results[symbol] = pd.DataFrame()
        return results
