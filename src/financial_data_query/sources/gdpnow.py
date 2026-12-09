import os
import re
import time
import urllib.request
from datetime import date
import pandas as pd
from financial_data_query.base import DataSourceFetcher, validate_symbol
from financial_data_query.errors import FetchError
from financial_data_query.constants import XLS_CACHE_DIR


_URL = (
    "https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/"
    "research-and-data/data/gdpnow/GDPTrackingModelDataAndForecasts.xlsx"
)

# ---------------------------------------------------------------------------
# Canonical column schema
#
# The Atlanta Fed workbook stores the SAME table in two sheets:
#   * TrackingArchives  -> completed quarters (2014Q2 .. last advance estimate)
#                          rows = (forecast_date, quarter), clean headers
#   * TrackingHistory   -> the current quarter being nowcast (transposed:
#                          components as rows, forecast dates as columns)
# Combining both yields the complete GDPNow nowcast history.
#
# Canonical column names are the TrackingArchives headers with the base-year
# suffix ("$Bil 2009" / "$Bil 2017") stripped, so both sheets align.
# ---------------------------------------------------------------------------

# symbol -> canonical column name
_SYMBOL_MAP = {
    # Headline
    "gdp_nowcast": "GDP Nowcast",
    # Consumption
    "pce": "PCE",
    "pce_goods": "PCE Goods",
    "pce_services": "PCE Services",
    # Investment
    "gpdi": "GPDI",
    "fixed_investment": "Fixed Investment",
    "business_fixed_investment": "Business Fixed Investment",
    "equipment": "Equipment",
    "ip_products": "Intellectual Property Products",
    "structures": "Structures",
    "residential": "Residential",
    # Government
    "government": "Government",
    "federal": "Federal Govt",
    "state_local": "S&L",
    # Foreign sector
    "imports": "Imports",
    "goods_imports": "Goods imports",
    "services_imports": "Services imports",
    "exports": "Exports",
    "goods_exports": "Goods exports",
    "services_exports": "Services exports",
    # Levels ($Bil)
    "net_exports_current": "Net Exports (current)",
    "net_exports_previous": "Net Exports (previous)",
    "change_net_exports": "Change in net exports",
    "prev_change_inventories": "Previous change in private inventories",
    "curr_change_inventories": "Current change in private inventories",
    "change_inventory_investment": "Change in inventory investment",
    # Final sales
    "final_sales": "Final Sales",
    "final_sales_domestic": "Final Sales to Domestic Purchasers",
    "final_sales_private_domestic": "Final Sales to Private Domestic Purchasers",
    # BEA actuals / evaluation (completed quarters only)
    "bea_advance_estimate": "Advance Estimate From BEA",
    "advance_estimate_date": "Publication Date of Advance Estimate",
    "days_until_advance": "Days until advance estimate",
    "forecast_error": "Forecast Error",
    "data_releases": "Data releases",
}

# symbol -> unit suffix (None / absent = no suffix, e.g. dates and text)
_SYMBOL_UNITS = {
    "gdp_nowcast": "pct",
    "pce": "pct",
    "pce_goods": "pct",
    "pce_services": "pct",
    "gpdi": "pct",
    "fixed_investment": "pct",
    "business_fixed_investment": "pct",
    "equipment": "pct",
    "ip_products": "pct",
    "structures": "pct",
    "residential": "pct",
    "government": "pct",
    "federal": "pct",
    "state_local": "pct",
    "imports": "pct",
    "goods_imports": "pct",
    "services_imports": "pct",
    "exports": "pct",
    "goods_exports": "pct",
    "services_exports": "pct",
    "final_sales": "pct",
    "final_sales_domestic": "pct",
    "final_sales_private_domestic": "pct",
    "bea_advance_estimate": "pct",
    "forecast_error": "pct",
    "net_exports_current": "usd_billion",
    "net_exports_previous": "usd_billion",
    "change_net_exports": "usd_billion",
    "prev_change_inventories": "usd_billion",
    "curr_change_inventories": "usd_billion",
    "change_inventory_investment": "usd_billion",
    "days_until_advance": "days",
}

# Columns that are NOT numeric (kept as text / datetime)
_TEXT_COLS = {"Data releases"}
_DATE_COLS = {"Publication Date of Advance Estimate"}

# Full canonical column order (used to align both sheets before concat)
_CANONICAL_COLS = list(_SYMBOL_MAP.values())

# TrackingHistory component labels (normalized) -> canonical column.
# "Goods"/"Services" are resolved by section context (Imports vs Exports) at parse time.
_HISTORY_LABEL_MAP = {
    "Personal consumption expenditures (PCE)": "PCE",
    "PCE Goods": "PCE Goods",
    "PCE Services": "PCE Services",
    "Gross Private Domestic Investment (GPDI)": "GPDI",
    "Fixed Investment": "Fixed Investment",
    "Nonresidential": "Business Fixed Investment",
    "Equipment": "Equipment",
    "Intellectual Property Products": "Intellectual Property Products",
    "Structures": "Structures",
    "Residential": "Residential",
    "Government expenditures": "Government",
    "Federal": "Federal Govt",
    "State and Local": "S&L",
    "Imports": "Imports",
    "Exports": "Exports",
    "Net Exports (current)": "Net Exports (current)",
    "Net Exports (previous)": "Net Exports (previous)",
    "Change in net exports": "Change in net exports",
    "Previous change in private inventories": "Previous change in private inventories",
    "Current change in private inventories": "Current change in private inventories",
    "Change in inventory investment": "Change in inventory investment",
    "GDP Nowcast": "GDP Nowcast",
    "Final Sales": "Final Sales",
    "Final Sales to Domestic Purchasers": "Final Sales to Domestic Purchasers",
    "Final Sales to Private Domestic Purchasers": "Final Sales to Private Domestic Purchasers",
}

_META_LABELS = {"Number of Dates in Spreadsheet", "Last Date"}


def _norm(s) -> str:
    """Normalize a header/label to its canonical form.

    Strips leading "N-" numbering, "**" markers, and the base-year suffix
    ("$Bil 2009" / "$Bil 2017"), then collapses whitespace.
    """
    if s is None:
        return ""
    s = str(s).strip()
    s = re.sub(r"^\s*\d+\s*[-\u2013]\s*", "", s)        # leading "1-" number prefix
    s = s.replace("**", "")
    s = re.sub(r"\(\s*\$Bil\s*\d{4}\s*\)", "", s)        # "($Bil 2017)"
    s = re.sub(r",\s*\$Bil\s*\d{4}", "", s)              # ", $Bil 2009"
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _quarter_label(ts) -> str:
    """Convert a quarter-end timestamp to a 'YYYYQn' label."""
    ts = pd.Timestamp(ts)
    return f"{ts.year}Q{(ts.month - 1) // 3 + 1}"


class GdpnowFetcher(DataSourceFetcher):
    """Atlanta Fed GDPNow nowcast history.

    Combines the workbook's TrackingArchives (completed quarters) and
    TrackingHistory (current quarter) sheets into one table indexed by
    forecast_date. Each row also carries a 'quarter' label (the quarter being
    forecasted). Symbols are GDP components / evaluation fields.

    The .xlsx is cached on disk for one day (mtime-today check, like moea),
    and the parsed combined DataFrame is cached in memory per process.
    """

    source_name = "gdpnow"
    _fetches_full_data = True
    _full_df_cache: pd.DataFrame | None = None
    _symbol_unit_map = {s: {"value": u} for s, u in _SYMBOL_UNITS.items()}

    # ------------------------------------------------------------------
    # Daily .xlsx cache
    # ------------------------------------------------------------------

    def _xlsx_path(self) -> str:
        return os.path.join(XLS_CACHE_DIR, f"{self.source_name}.xlsx")

    @staticmethod
    def _is_today(path: str) -> bool:
        try:
            return date.fromtimestamp(os.path.getmtime(path)) == date.today()
        except OSError:
            return False

    def _download(self, dest_path: str) -> None:
        os.makedirs(XLS_CACHE_DIR, exist_ok=True)
        tmp_path = f"{dest_path}.{int(time.time())}.part"
        try:
            req = urllib.request.Request(_URL, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
            if data[:2] != b"PK":  # not a zip/xlsx -> likely an HTML error page
                raise FetchError("下載的檔案不是有效的 XLSX（可能來源已變動）")
            with open(tmp_path, "wb") as f:
                f.write(data)
            os.replace(tmp_path, dest_path)
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"Failed to download GDPNow workbook: {e}") from e
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

    def _read_sheet(self, path: str, sheet: str) -> pd.DataFrame:
        try:
            return pd.read_excel(path, sheet_name=sheet, header=None, engine="calamine")
        except ImportError as e:
            raise FetchError(
                "python-calamine 未安裝。\n請執行: pip install financial-data-query[gdpnow]"
            ) from e
        except Exception as e:
            raise FetchError(f"無法解析工作表 {sheet}: {e}") from e

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def _parse_archives(self, path: str) -> pd.DataFrame:
        grid = self._read_sheet(path, "TrackingArchives")
        headers = [_norm(c) for c in grid.iloc[0].tolist()]

        # Locate the index / quarter columns by their normalized names.
        try:
            date_idx = headers.index("Forecast Date")
            qtr_idx = headers.index("Quarter being forecasted")
        except ValueError as e:
            raise FetchError("TrackingArchives 找不到 Forecast Date / Quarter 欄位") from e

        # Map remaining columns: normalized header -> its grid column index.
        col_map = {}
        for ci, h in enumerate(headers):
            if ci in (date_idx, qtr_idx) or not h:
                continue
            if h in _CANONICAL_COLS:
                col_map[h] = ci

        data = grid.iloc[1:]
        idx = pd.to_datetime(data.iloc[:, date_idx], errors="coerce")
        qtr = data.iloc[:, qtr_idx].map(lambda v: _quarter_label(v) if pd.notna(v) else None)

        out = pd.DataFrame(index=pd.DatetimeIndex(idx))
        out["quarter"] = qtr.values
        for canon, ci in col_map.items():
            out[canon] = data.iloc[:, ci].values

        out = out[out.index.notna()]
        return self._finalize(out)

    def _parse_history(self, path: str) -> pd.DataFrame:
        grid = self._read_sheet(path, "TrackingHistory")

        # Date header row: the row (within the first few) with the most
        # datetime cells at column index >= 2. Only that row holds datetimes.
        header_row = None
        date_cols = []
        best = 0
        for r in range(min(5, len(grid))):
            cols = [
                c for c in range(2, grid.shape[1])
                if isinstance(grid.iat[r, c], pd.Timestamp) or hasattr(grid.iat[r, c], "year")
            ]
            if len(cols) > best:
                best, header_row, date_cols = len(cols), r, cols
        if header_row is None:
            raise FetchError("TrackingHistory 找不到預測日期列")

        dates = pd.DatetimeIndex([pd.Timestamp(grid.iat[header_row, c]) for c in date_cols])

        # Quarter label from the title row ("... for 2026q4").
        quarter = None
        for r in range(len(grid)):
            for c in range(2):
                m = re.search(r"for\s+(\d{4})\s*[qQ]\s*([1-4])", str(grid.iat[r, c] or ""))
                if m:
                    quarter = f"{m.group(1)}Q{m.group(2)}"
                    break
            if quarter:
                break

        # Component rows: label in column B (index 1) -> canonical series.
        series = {}
        section = None
        for r in range(header_row + 1, len(grid)):
            label = _norm(grid.iat[r, 1])
            if not label or label.startswith("Note") or label in _META_LABELS:
                continue
            if label == "Imports":
                section, canon = "imports", "Imports"
            elif label == "Exports":
                section, canon = "exports", "Exports"
            elif label == "Goods":
                canon = "Goods imports" if section == "imports" else "Goods exports"
            elif label == "Services":
                canon = "Services imports" if section == "imports" else "Services exports"
            else:
                canon = _HISTORY_LABEL_MAP.get(label)
            if canon is None or canon in series:
                continue
            series[canon] = [grid.iat[r, c] for c in date_cols]

        if not series:
            raise FetchError("TrackingHistory 找不到任何成分數列")

        out = pd.DataFrame(index=dates)
        out["quarter"] = quarter
        for canon, vals in series.items():
            out[canon] = vals
        return self._finalize(out)

    def _finalize(self, out: pd.DataFrame) -> pd.DataFrame:
        """Coerce dtypes and align to the canonical column order."""
        for canon in _CANONICAL_COLS:
            if canon not in out.columns:
                out[canon] = pd.NA
        out = out[["quarter"] + _CANONICAL_COLS]

        for canon in _CANONICAL_COLS:
            if canon in _TEXT_COLS:
                out[canon] = out[canon].where(out[canon].notna(), None).astype("object")
            elif canon in _DATE_COLS:
                out[canon] = pd.to_datetime(out[canon], errors="coerce")
            else:
                out[canon] = pd.to_numeric(out[canon], errors="coerce")

        out.index.name = None
        out.sort_index(inplace=True)
        return out

    # ------------------------------------------------------------------
    # Full-data assembly (disk cache + in-memory cache)
    # ------------------------------------------------------------------

    def _get_full_df(self) -> pd.DataFrame:
        if self._full_df_cache is not None:
            return self._full_df_cache

        path = self._xlsx_path()
        if not self._is_today(path):
            if os.path.exists(path):
                os.remove(path)
            self._download(path)

        archives = self._parse_archives(path)
        history = self._parse_history(path)

        combined = pd.concat([archives, history])
        combined = combined[~combined.index.duplicated(keep="last")]
        combined.sort_index(inplace=True)

        self._full_df_cache = combined
        return combined

    # ------------------------------------------------------------------
    # Public API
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

        try:
            df = self._get_full_df()
            canon = _SYMBOL_MAP[symbol]
            result = df[["quarter", canon]].rename(columns={canon: "value"})
            result = result.dropna(subset=["value"])
            if result.empty:
                raise FetchError(f"No data for symbol '{symbol}'")
            return result
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"GDPNow fetch failed: {e}") from e
