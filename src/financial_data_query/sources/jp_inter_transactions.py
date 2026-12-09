import pandas as pd
import requests
from financial_data_query.base import (
    DataSourceFetcher,
    validate_symbol,
    daily_cache_path,
    ensure_daily_file,
)
from financial_data_query.errors import FetchError

_URL = "https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/week.csv"

_SYMBOL_MAP = {
    "all": "all",
}


class JpInterTransactionsFetcher(DataSourceFetcher):
    """Japanese MOF International Transactions in Securities (Weekly).

    Fetches weekly data on outward/inward portfolio investment transactions
    from the Ministry of Finance of Japan. Unit: 100 million Yen.

    Outward (対外証券投資): Japanese residents investing abroad
    Inward (対内証券投資): Foreign residents investing in Japan
    """

    source_name = "jpInterTransactions"
    _default_unit = "100m_yen"
    _fetches_full_data = True

    _expected_columns = [
        "outward_equity_acq", "outward_equity_dis", "outward_equity_net",
        "outward_lt_debt_acq", "outward_lt_debt_dis", "outward_lt_debt_net",
        "outward_st_debt_acq", "outward_st_debt_dis", "outward_st_debt_net",
        "inward_equity_acq", "inward_equity_dis", "inward_equity_net",
        "inward_lt_debt_acq", "inward_lt_debt_dis", "inward_lt_debt_net",
        "inward_st_debt_acq", "inward_st_debt_dis", "inward_st_debt_net",
    ]

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        validate_symbol(symbol, _SYMBOL_MAP, self.source_name)

        dest = daily_cache_path(f"{self.source_name}.csv")

        def _fetch() -> bytes:
            resp = requests.get(_URL, timeout=30)
            resp.raise_for_status()
            return resp.content

        try:
            ensure_daily_file(dest, _fetch)
        except requests.RequestException as e:
            raise FetchError(f"Failed to fetch MOF international transactions data: {e}") from e

        try:
            df = pd.read_csv(
                dest,
                encoding="cp932",
                header=None,
                skiprows=14,
            )
        except Exception as e:
            raise FetchError(f"Failed to parse MOF CSV data: {e}") from e

        if df.empty:
            raise FetchError("No data rows found in MOF CSV")

        # Filter out trailing metadata rows (blank lines, footnotes)
        df = df.dropna(subset=[0]).copy()
        df = df[df[0].astype(str).str.match(r"^\d", na=False)].copy()

        df.index = pd.to_datetime(df[0].apply(self._parse_period))

        col_map = {
            1: "outward_equity_acq", 2: "outward_equity_dis", 3: "outward_equity_net",
            4: "outward_lt_debt_acq", 5: "outward_lt_debt_dis", 6: "outward_lt_debt_net",
            8: "outward_st_debt_acq", 9: "outward_st_debt_dis", 10: "outward_st_debt_net",
            12: "inward_equity_acq", 13: "inward_equity_dis", 14: "inward_equity_net",
            15: "inward_lt_debt_acq", 16: "inward_lt_debt_dis", 17: "inward_lt_debt_net",
            19: "inward_st_debt_acq", 20: "inward_st_debt_dis", 21: "inward_st_debt_net",
        }
        df = df[list(col_map)].rename(columns=col_map)

        for col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(",", "").str.strip(), errors="coerce"
            )

        df.sort_index(inplace=True)
        return df

    @staticmethod
    def _parse_period(s: str) -> str:
        """Parse period string to end date.

        Formats: '2005．1．2～ 1．8' → '2005.1.8'
                 '2006．12．31～ 2007．1．6' → '2007.1.6' (year-crossing)
        """
        s = s.replace("．", ".").strip()
        parts = s.split("~") if "~" in s else s.split("～")
        if len(parts) == 2:
            end = parts[1].strip()
            # If end part already contains a year (e.g., cross-year period), use as-is
            if len(end.split(".")) >= 3:
                return end
            year = parts[0].split(".")[0]
            return f"{year}.{end}"
        return s
