import requests
import pandas as pd
from datetime import datetime
from financial_data_query.base import DataSourceFetcher
from financial_data_query.constants import DATE_FORMAT
from financial_data_query.errors import FetchError

_API_BASE_URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"

# 商品代號對應至 security_term 的值
_SYMBOL_MAP = {
    "bill_4w": "4-Week",
    "bill_8w": "8-Week",
    "bill_13w": "13-Week",
    "bill_26w": "26-Week",
    "bill_52w": "52-Week",
    "note_2y": "2-Year",
    "note_3y": "3-Year",
    "note_5y": "5-Year",
    "note_7y": "7-Year",
    "note_10y": "10-Year",
    "bond_30y": "30-Year",
}

# 到期債務的 symbol
_DEBT_MATURITY_SYMBOL = "debtMaturity"

# 未來拍賣的 symbol 與端點
_UPCOMING_AUCTIONS_SYMBOL = "upcomingAuctions"
_UPCOMING_AUCTIONS_URL = (
    "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/upcoming_auctions"
)

# 未來拍賣回傳的欄位清單（使用 API 的原始欄位名稱；announcemt_date 為 API 原始拼字）
_UPCOMING_API_COLUMNS = [
    "record_date",
    "security_type",
    "security_term",
    "reopening",
    "cusip",
    "offering_amt",
    "announcemt_date",
    "auction_date",
    "issue_date",
]

# 未來拍賣的日期欄位
_UPCOMING_DATE_COLUMNS = ("record_date", "announcemt_date", "auction_date", "issue_date")

# API 欄位名稱 → 輸出欄位名稱的映射
_COLUMN_RENAME_MAP = {
    "offering_amt": "offering_amount",
}

# 回傳的欄位清單（使用 API 的原始欄位名稱）
_API_COLUMNS = [
    "issue_date",
    "security_term",
    "maturity_date",
    "int_rate",
    "avg_med_yield",
    "high_yield",
    "low_yield",
    "offering_amt",
    "total_accepted",
    "total_tendered",
    "bid_to_cover_ratio",
    "auction_format",
    # 一級交易商
    "primary_dealer_tendered",
    "primary_dealer_accepted",
    # 競爭 / 非競爭投標
    "comp_accepted",
    "comp_tendered",
    "noncomp_accepted",
    # 直接 / 間接投標人
    "direct_bidder_tendered",
    "direct_bidder_accepted",
    "indirect_bidder_tendered",
    "indirect_bidder_accepted",
    # SOMA
    "soma_tendered",
    "soma_accepted",
    # FIMA
    "fima_noncomp_tendered",
    "fima_noncomp_accepted",
    # 國庫零售
    "treas_retail_tenders_accepted",
    # 投標筆數
    "comp_tenders_accepted",
    "noncomp_tenders_accepted",
    "treas_retail_accepted",
]

# 非數值欄位（日期欄位和字串欄位），其餘 _API_COLUMNS 全部為數值
_NON_NUMERIC_COLUMNS = {"issue_date", "maturity_date", "security_term", "auction_format"}

def _get_numeric_columns():
    """從 _API_COLUMNS 自動派生出數值欄位清單。"""
    result = []
    for col in _API_COLUMNS:
        renamed = _COLUMN_RENAME_MAP.get(col, col)
        if renamed not in _NON_NUMERIC_COLUMNS:
            result.append(renamed)
    return result

# 每頁最大筆數
_PAGE_SIZE = 10000

# Module-level caches to avoid re-downloading the full API response.
# These persist across query() calls within the same process.
_cached_df: pd.DataFrame | None = None

# Raw API records, used by _calculate_debt_maturity for on-the-fly aggregation
_cached_raw_records: list | None = None

# Debt maturity calculation cache: keyed by (start_date, end_date)
_debt_maturity_cache: dict[tuple[str, str], tuple[datetime, pd.DataFrame]] | None = None

# Upcoming auctions cache: (timestamp, DataFrame)。排程持續更新，使用短 TTL。
_upcoming_cache: tuple[datetime, pd.DataFrame] | None = None
_UPCOMING_CACHE_TTL_HOURS = 1


class UsTreasuryFetcher(DataSourceFetcher):
    """美國財政部公債拍賣資料來源。"""

    source_name = "usTreasuryApi"
    _column_units = {
        "int_rate": "pct", "avg_med_yield": "pct", "high_yield": "pct", "low_yield": "pct",
        "offering_amount": "usd", "total_accepted": "usd", "total_tendered": "usd",
        "bid_to_cover_ratio": "ratio",
        "primary_dealer_tendered": "usd", "primary_dealer_accepted": "usd",
        "comp_accepted": "usd", "comp_tendered": "usd", "noncomp_accepted": "usd",
        "direct_bidder_tendered": "usd", "direct_bidder_accepted": "usd",
        "indirect_bidder_tendered": "usd", "indirect_bidder_accepted": "usd",
        "soma_tendered": "usd", "soma_accepted": "usd",
        "fima_noncomp_tendered": "usd", "fima_noncomp_accepted": "usd",
        "treas_retail_tenders_accepted": "usd", "treas_retail_accepted": "usd",
        "comp_tenders_accepted": "count", "noncomp_tenders_accepted": "count",
        "t_bills": "usd", "t_notes": "usd", "t_bonds": "usd", "tips": "usd", "frns": "usd",
        # 未來拍賣（offering_amt 單位為百萬美元）
        "offering_amt": "usd_million",
    }
    # Full data caching: API returns ALL auction records across all pages; no date filtering.
    # For regular symbols: full auction data is stored, query layer filters by start/end.
    # For debtMaturity: raw records are downloaded and aggregated on-the-fly using start/end.
    # _fetches_full_data = True: disk cache stores the complete data;
    # query layer filters by start/end on each read.
    _fetches_full_data = True

    @property
    def _expected_columns(self):
        """Expected output column names (after rename). Used for disk cache schema validation."""
        result = list(_API_COLUMNS)
        for old_name, new_name in _COLUMN_RENAME_MAP.items():
            if old_name in result:
                result[result.index(old_name)] = new_name
        return result

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        if symbol == _DEBT_MATURITY_SYMBOL:
            if not end:
                raise FetchError(
                    f"使用 '{_DEBT_MATURITY_SYMBOL}' 時，必須指定 end 參數（到期截止日期）"
                )
            try:
                end_date = datetime.strptime(end, DATE_FORMAT)
            except (ValueError, TypeError):
                raise FetchError(
                    f"end 參數格式錯誤，必須為 YYYY-MM-DD，收到: '{end}'"
                )
            today = datetime.now()
            if end_date <= today:
                raise FetchError(
                    f"end 必須晚於今日（{today.strftime(DATE_FORMAT)}），收到: {end}"
                )
            start_date = today if not start else datetime.strptime(start, DATE_FORMAT)
            if end_date <= start_date:
                raise FetchError(
                    f"end 必須晚於 start（{start_date.strftime(DATE_FORMAT)}），收到: {end}"
                )
            return self._calculate_debt_maturity(start_date, end_date)

        if symbol == _UPCOMING_AUCTIONS_SYMBOL:
            return self._get_upcoming_auctions(start)

        if symbol == "allBond":
            security_term = None
        elif symbol in _SYMBOL_MAP:
            security_term = _SYMBOL_MAP[symbol]
        else:
            valid_symbols = (
                list(_SYMBOL_MAP.keys())
                + [_DEBT_MATURITY_SYMBOL, _UPCOMING_AUCTIONS_SYMBOL]
                + ["allBond"]
            )
            raise FetchError(
                f"無效的商品代號 '{symbol}'。"
                f"有效的代號為: {', '.join(valid_symbols)}"
            )

        df = self._get_full_dataframe()

        if security_term:
            df = df[df["security_term"] == security_term]

        if df.empty:
            term_desc = security_term if security_term else "所有期限"
            raise FetchError(
                f"找不到期限為「{term_desc}」的拍賣資料"
            )

        return df

    def _get_full_dataframe(self) -> pd.DataFrame:
        """取得完整的 DataFrame（使用模組層快取）。"""
        global _cached_df
        if _cached_df is not None:
            return _cached_df

        all_records = self._fetch_all_pages()
        _cached_df = self._parse_records(all_records)
        return _cached_df

    def _fetch_all_pages(self, base_url: str = _API_BASE_URL):
        """從 API 撷取所有頁面的資料。"""
        all_records = []
        page_number = 1

        while True:
            params = {"page[number]": page_number, "page[size]": _PAGE_SIZE}

            resp = requests.get(base_url, params=params, timeout=60)

            if resp.status_code != 200:
                raise FetchError(
                    f"財政部 API 錯誤 ({resp.status_code}): {resp.text[:200]}"
                )

            data = resp.json()
            records = data.get("data", [])

            if not records:
                break

            all_records.extend(records)

            # 如果回傳筆數少於 page[size]，表示已讀取完畢
            if len(records) < _PAGE_SIZE:
                break

            page_number += 1

        return all_records

    def _get_raw_records(self) -> list:
        """取得原始記錄（使用模組層快取）。"""
        global _cached_raw_records
        if _cached_raw_records is not None:
            return _cached_raw_records

        _cached_raw_records = self._fetch_all_pages()
        return _cached_raw_records

    def _get_upcoming_auctions(self, start: str | None = None) -> pd.DataFrame:
        """取得未來即將拍賣的公債資料（使用模組層快取，短 TTL）。

        回傳的 DataFrame 以 auction_date 為 index，end 由查詢層依拍賣日篩選。
        此端點會保留少量拍賣日已過的排程記錄；未指定 start 時，
        預設只回傳拍賣日 >= 今天的資料。
        """
        df = self._load_upcoming_auctions()

        if start:
            try:
                lower_ts = pd.Timestamp(start)
            except ValueError:
                raise FetchError(
                    f"start 參數格式錯誤，必須為 YYYY-MM-DD，收到: '{start}'"
                )
        else:
            lower_ts = pd.Timestamp(datetime.now().date())

        df = df[df.index >= lower_ts]

        if df.empty:
            raise FetchError(
                f"找不到拍賣日在「{lower_ts.strftime(DATE_FORMAT)}」之後的未來拍賣資料"
            )

        return df

    def _load_upcoming_auctions(self) -> pd.DataFrame:
        """取得完整排程記錄（使用模組層快取，短 TTL）。"""
        global _upcoming_cache
        if _upcoming_cache is not None:
            cache_ts, cache_df = _upcoming_cache
            if (datetime.now() - cache_ts).total_seconds() < _UPCOMING_CACHE_TTL_HOURS * 3600:
                return cache_df

        records = self._fetch_all_pages(_UPCOMING_AUCTIONS_URL)

        if not records:
            raise FetchError("找不到未來拍賣的資料")

        df = self._parse_upcoming_records(records)
        _upcoming_cache = (datetime.now(), df)
        return df

    @staticmethod
    def _parse_upcoming_records(records):
        """將未來拍賣記錄解析為 DataFrame（以 auction_date 為 index）。"""
        df = pd.DataFrame(records)

        # API 會回傳所有欄位；手動過濾為需要的欄位
        existing_cols = [c for c in _UPCOMING_API_COLUMNS if c in df.columns]
        df = df[existing_cols]

        # API 使用 "null" 字串表示空值，轉換為 NaN
        df.replace("null", pd.NA, inplace=True)

        # 轉換日期欄位
        for col in _UPCOMING_DATE_COLUMNS:
            df[col] = pd.to_datetime(df[col])

        # 轉換數值欄位（offering_amt 單位為百萬美元）
        if "offering_amt" in df.columns:
            df["offering_amt"] = pd.to_numeric(df["offering_amt"], errors="coerce")

        # 依拍賣日排序並設為 index
        df = df.sort_values("auction_date")
        df.set_index("auction_date", inplace=True)

        return df

    def _calculate_debt_maturity(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """計算指定日期範圍內到期的債務規模，依債券類型分類。

        Args:
            start_date: 起始日期（預設今天）。
            end_date: 截止日期。

        Returns:
            DataFrame 包含各債券類型的到期債務總額。
        """
        global _debt_maturity_cache
        if _debt_maturity_cache is None:
            _debt_maturity_cache = {}

        cache_key = (start_date.strftime(DATE_FORMAT), end_date.strftime(DATE_FORMAT))
        if cache_key in _debt_maturity_cache:
            cache_date, cache_df = _debt_maturity_cache[cache_key]
            if (datetime.now() - cache_date).days < 1:
                return cache_df.copy()

        records = self._get_raw_records()

        maturing_records = []
        for r in records:
            mat_str = r.get("maturity_date", "")
            out_str = r.get("currently_outstanding")

            try:
                mat_date = datetime.strptime(mat_str, DATE_FORMAT)
            except (ValueError, TypeError):
                continue

            if not (start_date <= mat_date <= end_date):
                continue

            if not out_str or out_str == "null":
                offering_amt = r.get("offering_amt", "")
                if not offering_amt or offering_amt == "null":
                    continue
                out_str = offering_amt

            maturing_records.append(r)

        if not maturing_records:
            raise FetchError(
                f"在日期範圍「{start_date.strftime(DATE_FORMAT)} ~ {end_date.strftime(DATE_FORMAT)}」內找不到到期的債務資料"
            )

        from collections import defaultdict

        cusip_groups = defaultdict(list)
        for r in maturing_records:
            cusip_groups[r.get("cusip")].append(r)

        latest_per_cusip = []
        for cusip, rs in cusip_groups.items():
            rs.sort(key=lambda x: x.get("issue_date", ""), reverse=True)
            latest_per_cusip.append(rs[0])

        result = {
            "T_Bills": 0,
            "T_Notes": 0,
            "T_Bonds": 0,
            "TIPS": 0,
            "FRNs": 0,
        }

        for r in latest_per_cusip:
            out_str = r.get("currently_outstanding", "")
            if not out_str or out_str == "null":
                out_str = r.get("offering_amt", "0")
            out_val = float(out_str or 0)
            inflation = r.get("inflation_index_security", "No")
            floating = r.get("floating_rate", "No")
            sec_type = r.get("security_type", "")

            if inflation == "Yes":
                result["TIPS"] += out_val
            elif floating == "Yes":
                result["FRNs"] += out_val
            elif sec_type == "Bill":
                result["T_Bills"] += out_val
            elif sec_type == "Note":
                result["T_Notes"] += out_val
            elif sec_type == "Bond":
                result["T_Bonds"] += out_val

        df = pd.DataFrame([result], index=[pd.Timestamp(start_date)])
        df.attrs["start_date"] = start_date.strftime(DATE_FORMAT)
        df.attrs["end_date"] = end_date.strftime(DATE_FORMAT)

        _debt_maturity_cache[cache_key] = (datetime.now(), df)
        return df

    @staticmethod
    def _parse_records(records):
        """將 API 回傳的記錄解析為 DataFrame。"""
        df = pd.DataFrame(records)

        # API 會忽略 $select，回傳所有欄位；手動過濾為需要的欄位
        existing_cols = [c for c in _API_COLUMNS if c in df.columns]
        df = df[existing_cols]

        # 重新命名欄位（例如 offering_amt → offering_amount）
        df.rename(columns=_COLUMN_RENAME_MAP, inplace=True)

        # API 使用 "null" 字串表示空值，轉換為 NaN
        df.replace("null", pd.NA, inplace=True)

        # 轉換日期欄位
        df["issue_date"] = pd.to_datetime(df["issue_date"])
        df["maturity_date"] = pd.to_datetime(df["maturity_date"])
        df.set_index("issue_date", inplace=True)

        # 轉換數值欄位（從 _API_COLUMNS 自動派生）
        for col in _get_numeric_columns():
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        return df
