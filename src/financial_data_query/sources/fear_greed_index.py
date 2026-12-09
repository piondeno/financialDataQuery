import pandas as pd
import requests

from financial_data_query.base import DataSourceFetcher
from financial_data_query.constants import DATE_FORMAT
from financial_data_query.errors import FetchError

# CNN 官方 dataviz JSON API（無需解析 HTML）。
# 參考 https://github.com/rambda/fear-greed-index 的调用方式：
# 必須使用瀏覽器般的 headers，否則 CNN 回傳非 JSON（403/挑戰頁）。
_API_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.cnn.com/markets/fear-and-greed",
    "Accept": "application/json",
    "Accept-Encoding": "gzip, deflate, br",
}

# 快照 symbol（單列：當前總分 + 各期前值 + 各成分當前分數/評級）
_CURRENT_SYMBOL = "current"

# 歷史序列 symbol -> API 節點 key。
# fear_greed 的 value 為 0-100 總分；成分 symbol 的 value 為該成分
# 的「原始指標值」（VIX 點位、S&P 500 點位、垃圾債利差 %…），非 0-100 分數。
_HISTORICAL_SYMBOLS = {
    "fear_greed": "fear_and_greed_historical",
    "market_momentum_sp500": "market_momentum_sp500",
    "market_momentum_sp125": "market_momentum_sp125",
    "stock_price_strength": "stock_price_strength",
    "stock_price_breadth": "stock_price_breadth",
    "put_call_options": "put_call_options",
    "market_volatility_vix": "market_volatility_vix",
    "market_volatility_vix_50": "market_volatility_vix_50",
    "junk_bond_demand": "junk_bond_demand",
    "safe_haven_demand": "safe_haven_demand",
}

# 七因子（+ CNN 另附的兩個替代序列）節點 key，用於快照的成分分數拆解。
_COMPONENT_KEYS = [
    "junk_bond_demand",
    "market_volatility_vix",
    "market_volatility_vix_50",
    "put_call_options",
    "market_momentum_sp500",
    "market_momentum_sp125",
    "stock_price_strength",
    "stock_price_breadth",
    "safe_haven_demand",
]

# CNN 的 graphdata 端點只保留約 6 年的 rolling window；實測 date 參數
# （graphdata/YYYY-MM-DD）早於約 5 年會回 HTTP 500。預設/上限回溯設為 5 年，
# 並對更早的 start 做鉗制，既符合「延長到 5 年」又對 rolling window 的漂移留安全邊界。
_MAX_LOOKBACK_DAYS = 1826  # ~5 years

# Module-level cache of raw API payloads, keyed by the resolved date parameter
# ("" = 預設端點，僅近 1 年）。index 每日更新，單次程序內快取即可。
_payload_cache: dict[str, dict] = {}


class FearGreedIndexFetcher(DataSourceFetcher):
    """CNN Fear & Greed Index（恐慌贪婪指数）資料來源。

    透過 CNN 官方 dataviz JSON API 取得：
      - `current`：當前總分/評級、各期前值、各成分當前分數與評級（單列快照）。
      - `fear_greed`：總指數歷史序列（value = 0-100 分數）。
      - 各成分 symbol：該成分原始指標歷史（value = 指標值）+ 評級。

    歷史序列透過 date 參數端點（graphdata/YYYY-MM-DD）回溯，最長約 5 年；
    未指定 start 時預設取最大可用窗口（約 5 年）。
    """

    source_name = "fearGreedIndex"

    _symbol_unit_map = {
        "fear_greed": {"value": "score_0_100"},
        "market_volatility_vix": {"value": "index_pts"},
        "market_volatility_vix_50": {"value": "index_pts"},
        "market_momentum_sp500": {"value": "index_pts"},
        "market_momentum_sp125": {"value": "index_pts"},
        "stock_price_breadth": {"value": "index_pts"},
        "junk_bond_demand": {"value": "pct"},
        "stock_price_strength": {"value": "ratio"},
        "put_call_options": {"value": "ratio"},
        "safe_haven_demand": {"value": "ratio"},
        "current": {
            "score": "0_100",
            "previous_close": "0_100",
            "previous_1_week": "0_100",
            "previous_1_month": "0_100",
            "previous_1_year": "0_100",
            **{f"{c}_score": "0_100" for c in _COMPONENT_KEYS},
        },
    }

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        if symbol == _CURRENT_SYMBOL:
            return self._build_current(self._get_current_payload())

        api_key = _HISTORICAL_SYMBOLS.get(symbol)
        if api_key is None:
            valid = [_CURRENT_SYMBOL] + sorted(_HISTORICAL_SYMBOLS.keys())
            raise FetchError(
                f"Invalid symbol '{symbol}' for {self.source_name}. "
                f"Must be one of: {', '.join(valid)}"
            )

        data = self._get_history_payload(start)
        return self._build_series(data, api_key)

    # ------------------------------------------------------------------
    # Fetching / caching
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_start(start: str | None) -> str:
        """Resolve the date-parameter for the graphdata historical endpoint.

        回傳 YYYY-MM-DD 作為歷史窗口起始日。None 或早於 rolling-window
        下限（~5 年）的 start 會被鉗制到下限。
        """
        floor = pd.Timestamp.now().normalize() - pd.Timedelta(days=_MAX_LOOKBACK_DAYS)
        if not start:
            return floor.strftime(DATE_FORMAT)
        try:
            req = pd.Timestamp(start).normalize()
        except (ValueError, TypeError):
            return floor.strftime(DATE_FORMAT)
        return max(req, floor).strftime(DATE_FORMAT)

    def _get_current_payload(self) -> dict:
        """預設端點（僅近 1 年 + 當前快照），供 current 使用，較輕量。"""
        return self._fetch_payload(_API_URL, "")

    def _get_history_payload(self, start: str | None) -> dict:
        """date 參數端點，回傳 [max(start, floor), 今日] 的較長歷史（最長 ~5 年）。

        若 date 端點失敗（rolling window 收縮等），退回預設端點（近 1 年）。
        """
        resolved = self._resolve_start(start)
        try:
            return self._fetch_payload(f"{_API_URL}/{resolved}", resolved)
        except FetchError:
            return self._fetch_payload(_API_URL, "")

    def _fetch_payload(self, url: str, cache_key: str) -> dict:
        """Fetch and validate a graphdata payload (cached per process by key)."""
        if cache_key in _payload_cache:
            return _payload_cache[cache_key]

        try:
            resp = requests.get(url, headers=_HEADERS, timeout=30)
        except requests.RequestException as e:
            raise FetchError(f"CNN Fear & Greed API 請求失敗: {e}") from e

        if resp.status_code != 200:
            raise FetchError(
                f"CNN Fear & Greed API 錯誤 ({resp.status_code}): {resp.text[:200]}"
            )

        try:
            data = resp.json()
        except ValueError as e:
            raise FetchError("CNN Fear & Greed API 回傳非 JSON 資料") from e

        if not isinstance(data, dict) or "fear_and_greed" not in data:
            raise FetchError("CNN Fear & Greed API 回傳格式不如預期（缺少 fear_and_greed）")

        _payload_cache[cache_key] = data
        return data

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_ts(ts):
        """Parse an epoch-ms number or ISO string into a tz-naive Timestamp."""
        if isinstance(ts, (int, float)):
            return pd.to_datetime(float(ts), unit="ms")
        t = pd.Timestamp(str(ts).replace("Z", "+00:00"))
        if t.tzinfo is not None:
            t = t.tz_convert(None)
        return t

    def _build_series(self, data: dict, api_key: str) -> pd.DataFrame:
        """Build a historical time series (columns: value, rating)."""
        node = data.get(api_key)
        if not isinstance(node, dict):
            raise FetchError(f"CNN Fear & Greed API 缺少 '{api_key}' 節點")

        points = node.get("data") or []
        rows = []
        for p in points:
            x = p.get("x")
            if x is None:
                continue
            try:
                ts = self._parse_ts(x)
            except (ValueError, TypeError):
                continue
            rows.append((ts, p.get("y"), p.get("rating")))

        if not rows:
            raise FetchError(f"'{api_key}' 沒有可用的歷史資料")

        df = pd.DataFrame(rows, columns=["date", "value", "rating"])
        df = df.set_index("date").sort_index()
        df = df[~df.index.duplicated(keep="last")]
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df[df["value"].notna()]
        return df

    def _build_current(self, data: dict) -> pd.DataFrame:
        """Build the current snapshot as a single-row DataFrame."""
        fg = data.get("fear_and_greed")
        if not isinstance(fg, dict):
            raise FetchError("CNN Fear & Greed API 缺少 'fear_and_greed' 節點")

        ts = self._parse_ts(fg.get("timestamp"))
        row = {
            "score": fg.get("score"),
            "rating": fg.get("rating"),
            "previous_close": fg.get("previous_close"),
            "previous_1_week": fg.get("previous_1_week"),
            "previous_1_month": fg.get("previous_1_month"),
            "previous_1_year": fg.get("previous_1_year"),
        }
        for comp in _COMPONENT_KEYS:
            node = data.get(comp)
            if isinstance(node, dict):
                row[f"{comp}_score"] = node.get("score")
                row[f"{comp}_rating"] = node.get("rating")

        df = pd.DataFrame([row], index=pd.DatetimeIndex([ts], name="date"))
        return df
