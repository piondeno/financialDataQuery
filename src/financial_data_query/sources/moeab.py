from abc import ABC
import os
import re
import shutil
import tempfile
import time
from datetime import date
import pandas as pd
from financial_data_query.base import DataSourceFetcher, _filter_by_date
from financial_data_query.errors import FetchError
from financial_data_query.constants import ROC_EPOCH_AD, MOEA_EARLIEST_DATE, XLS_CACHE_DIR

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import Select as SelSelect
    from webdriver_manager.chrome import ChromeDriverManager

    _HAS_DEPS = True
except ImportError:
    _HAS_DEPS = False

# Region names in the MOEA website tables ( Traditional Chinese)
REGION_NAMES = ["地區別總計", "美國", "日本", "中國大陸及香港", "東協", "歐洲", "其他地區"]

# Max seconds to wait for Chrome to finish writing the downloaded .xls
_DOWNLOAD_TIMEOUT_SECONDS = 40


class MoeaFetcher(DataSourceFetcher, ABC):
    """Fetch export order data from MOEA (經濟部) website.

    Data source: https://service.moea.gov.tw/EE520/investigate/InvestigateBA.aspx

    Data acquisition (since 2026-11-30, replaced HTML panel scraping):
    1. If a .xls downloaded TODAY exists at {XLS_CACHE_DIR}/moea.xls, parse
       it locally — no browser needed.
    2. Otherwise: delete the stale .xls, open the page, run the query
       interaction (date/checkboxes/查詢), then click 下載報表
       (#ContentPlaceHolder1_btnDownloadReport) and wait for Chrome to write
       the file (InquireAdvance.xls, real OLE2; parse with python-calamine).
    3. FAIL FAST: download/parse failure raises FetchError, no HTML fallback.

    NOTE ON VALUES: the website TABLE displays rounded integers, but the
    .xls export contains the original decimal values. Since 2026-11-30 this
    source returns the original (more precise) values (user decision A).
    Cells the website shows as "-" are 0 in the export and are returned as 0.

    Symbol format: "商品代號_地區"
    Examples: "化學品_美國", "電子產品_日本", "機械_中國大陸及香港"

    Available commodity codes (商品代號):
        化學品, 塑膠、橡膠及其製品, 紡織品, 基本金屬及其製品,
        電子產品, 機械, 電機產品, 資訊與通信產品,
        運輸工具及其設備, 光學器材, 礦產品, 其他,
        貨品類別總計

    Available regions (地區):
        美國, 日本, 中國大陸及香港, 東協, 歐洲, 其他地區
    """

    source_name = "moea"
    _default_unit = "usd"
    base_url = "https://service.moea.gov.tw/EE520/investigate/InvestigateBA.aspx"
    _full_data_cache: dict = {}

    def _get_full_data_cached(self) -> pd.DataFrame:
        if self.source_name not in self._full_data_cache:
            self._full_data_cache[self.source_name] = self._get_full_data()
        return self._full_data_cache[self.source_name]

    # Valid commodity codes for validation/error messages
    VALID_COMMODITIES = [
        "化學品", "塑膠、橡膠及其製品", "紡織品", "基本金屬及其製品",
        "電子產品", "機械", "電機產品", "資訊與通信產品",
        "運輸工具及其設備", "光學器材", "礦產品", "其他",
        "貨品類別總計",
    ]

    # ------------------------------------------------------------------
    # Daily .xls cache
    # ------------------------------------------------------------------

    def _xls_path(self) -> str:
        return os.path.join(XLS_CACHE_DIR, f"{self.source_name}.xls")

    @staticmethod
    def _is_today(path: str) -> bool:
        """True if the file exists and was last modified today."""
        try:
            return date.fromtimestamp(os.path.getmtime(path)) == date.today()
        except OSError:
            return False

    # ------------------------------------------------------------------
    # Browser download
    # ------------------------------------------------------------------

    def _download_xls(self, dest_path: str) -> None:
        """Open the page, run the query interaction, click 下載報表,
        wait for Chrome to write the file, move it to dest_path."""
        os.makedirs(XLS_CACHE_DIR, exist_ok=True)
        tmp_dir = tempfile.mkdtemp(prefix=f"{self.source_name}_", dir=XLS_CACHE_DIR)
        driver = self._create_driver()
        try:
            driver.execute_cdp_cmd(
                "Page.setDownloadBehavior",
                {"behavior": "allow", "downloadPath": tmp_dir},
            )
            driver.get(self.base_url)
            time.sleep(2)
            WebDriverWait(driver, 15).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            # _interact_page ends by confirming the results panel is present,
            # which is also the precondition for the 下載報表 button.
            self._interact_page(driver)
            btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.ID, "ContentPlaceHolder1_btnDownloadReport")
                )
            )
            btn.click()
            downloaded = self._wait_download(tmp_dir)
            shutil.move(downloaded, dest_path)
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"MOEA download failed: {e}") from e
        finally:
            driver.quit()
            shutil.rmtree(tmp_dir, ignore_errors=True)

    @staticmethod
    def _wait_download(tmp_dir: str) -> str:
        """Wait for Chrome to finish a download in tmp_dir; return its path."""
        deadline = time.time() + _DOWNLOAD_TIMEOUT_SECONDS
        while time.time() < deadline:
            time.sleep(1)
            files = [f for f in os.listdir(tmp_dir) if not f.endswith(".crdownload")]
            if files:
                time.sleep(1)  # let Chrome finish flushing the file
                return os.path.join(tmp_dir, files[0])
        raise FetchError("下載報表失敗：等待瀏覽器下載逾時")

    # ------------------------------------------------------------------
    # Parsing (.xls cross-table grid)
    # ------------------------------------------------------------------

    def _parse_xls_grid(self, path: str) -> pd.DataFrame:
        """Parse the 下載報表 .xls cross-table into (month-end index, 商品_地區 cols).

        Grid layout (verified 2026-11-30, 512x94):
        - Row with col0 == "項目別": first region ("地區別總計") name is on
          THIS row; the other region names are on the NEXT row.
        - Subtotal row: "貨品類別總計" at each region's start column.
        - Item row: 12 commodity names between region start columns.
        - Data rows: col0 = ROC year ("73年", only on first month of year),
          col1 = month ("9月"), value cells are STRINGS ("2,506.95").
        - Trailing junk rows ("\\t\\t") fail the month regex and are skipped.

        NOTE: values here are the ORIGINAL decimals (the website table only
        displays rounded integers). Cells shown as "-" on the website are 0
        in the export.
        """
        try:
            g = pd.read_excel(path, header=None, engine="calamine")
        except ImportError as e:
            raise FetchError(
                "python-calamine 未安裝。\n請執行: pip install financial-data-query[moea]"
            ) from e
        except Exception as e:
            raise FetchError(f"無法解析 {path}: {e}") from e

        def cell(r: int, c: int) -> str:
            v = g.iat[r, c]
            return "" if pd.isna(v) else str(v).strip()

        hdr = None
        for r in range(min(10, len(g))):
            if cell(r, 0) == "項目別":
                hdr = r
                break
        if hdr is None:
            raise FetchError("無法解析表格: 找不到 項目別 表頭列")
        region_row, subtotal_row, item_row, data_start = hdr + 1, hdr + 2, hdr + 3, hdr + 4

        # Region start columns: scan BOTH header rows per column
        # (地區別總計's name sits on the 項目別 row, others on the next row).
        starts = []
        for c in range(2, g.shape[1]):
            t = cell(region_row, c) or cell(hdr, c)
            if t and (t in REGION_NAMES):
                starts.append((c, t))
        if not starts:
            raise FetchError("無法解析表格: 找不到地區欄位")

        col_symbols: dict[int, str] = {}
        for i, (start, region) in enumerate(starts):
            end = starts[i + 1][0] if i + 1 < len(starts) else g.shape[1]
            if cell(subtotal_row, start) == "貨品類別總計":
                col_symbols[start] = f"貨品類別總計_{region}"
            for c in range(start + 1, end):
                t = cell(item_row, c)
                if t:
                    col_symbols[c] = f"{t}_{region}"
        if not col_symbols:
            raise FetchError("無法解析表格: 找不到商品欄位")

        current_year_roc = None
        data_records = []
        for r in range(data_start, len(g)):
            c0, c1 = cell(r, 0), cell(r, 1)
            year_match = re.match(r"(\d+)\s*年", c0)
            if year_match:
                current_year_roc = int(year_match.group(1))
            month_match = re.match(r"(\d+)\s*月", c1)
            if not month_match or current_year_roc is None:
                continue
            try:
                date_val = pd.Timestamp(
                    f"{current_year_roc + ROC_EPOCH_AD}-{int(month_match.group(1)):02d}-01"
                ) + pd.offsets.MonthEnd(0)
            except Exception:
                continue

            record = {"__date__": date_val}
            has_data = False
            for c, symbol in col_symbols.items():
                if c >= g.shape[1]:
                    continue
                raw = cell(r, c).replace(",", "").replace("，", "")
                if raw and raw != "-":
                    try:
                        record[symbol] = float(raw)
                        has_data = True
                    except ValueError:
                        record[symbol] = None
                else:
                    record[symbol] = None
            if has_data:
                data_records.append(record)

        if not data_records:
            raise FetchError("表格中找不到有效資料")

        result_df = pd.DataFrame(data_records)
        result_df.set_index("__date__", inplace=True)
        result_df.index.name = None  # keep historical DataFrame contract

        result_df.sort_index(inplace=True)
        if result_df.empty:
            raise FetchError("表格無有效資料")

        return result_df

    def _is_valid_symbol(self, col_name: str) -> bool:
        """Check if a column name looks like a valid MOEA symbol (commodity_region)."""
        # A valid symbol contains at least one commodity code AND one region name
        has_commodity = any(comm in col_name for comm in self.VALID_COMMODITIES)
        has_region = any(region in col_name for region in REGION_NAMES)

        # Also check if column name contains both a comma (from Chinese list items like "塑膠、橡膠") and region
        return has_commodity and has_region

    def _create_driver(self):
        options = Options()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])

        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=options)

    def _interact_page(self, driver) -> str:
        """Automate MOEA website interaction steps.

        Steps:
        1. Select date '73年9月' from dropdown
        2-4. Check tree-view checkboxes (Item1n0, Item2n0, Item2n1, Item3n0, Item3n1)
        5. Click query button and wait for results
        6. Return panVaule panel content as HTML string
        """
        wait = WebDriverWait(driver, 20)

        # Step 1: Select date '73年9月' from dropdown
        ddl = wait.until(EC.presence_of_element_located(
            (By.ID, "ContentPlaceHolder1_ddlDateBeg")
        ))
        select = SelSelect(ddl)

        found_date = False
        for opt in select.options:
            if MOEA_EARLIEST_DATE in opt.text:
                select.select_by_visible_text(MOEA_EARLIEST_DATE)
                found_date = True
                break

        if not found_date:
            # Fallback: try to find any option containing '73' and '9月'
            options_el = ddl.find_elements(By.TAG_NAME, "option")
            for opt in options_el:
                text = opt.text
                if "73" in text and "9月" in text:
                    driver.execute_script("arguments[0].selected = true;", opt)
                    found_date = True
                    break

        if not found_date:
            # Final fallback: select second option (index 1, first data entry after default)
            try:
                select.select_by_index(1)
            except Exception:
                pass  # If no options available, continue anyway

        time.sleep(1)

        # Steps 2-4: Check tree-view checkboxes
        checkbox_ids = [
            "ContentPlaceHolder1_tvItem1n0CheckBox",
            "ContentPlaceHolder1_tvItem2n0CheckBox",
            "ContentPlaceHolder1_tvItem2n1CheckBox",
            "ContentPlaceHolder1_tvItem3n0CheckBox",
            "ContentPlaceHolder1_tvItem3n1CheckBox",
        ]

        for cb_id in checkbox_ids:
            try:
                cb = wait.until(EC.presence_of_element_located((By.ID, cb_id)))
                if not cb.is_selected():
                    driver.execute_script("arguments[0].click();", cb)
                time.sleep(0.5)
            except Exception as e:
                # Some checkboxes may not exist - continue anyway
                print(f"Warning: Checkbox {cb_id} not found: {e}")

        # Step 5: Click query button and wait for page to complete
        btn_query = wait.until(EC.element_to_be_clickable(
            (By.ID, "ContentPlaceHolder1_btnQuery")
        ))
        btn_query.click()

        # Wait for postback and data loading
        time.sleep(3)

        # Try to detect any loading states
        try:
            wait.until(lambda d: not any(
                loading_cls in d.execute_script("return document.body.className;")
                for loading_cls in ["loading", "wait", "busy"]
            ))
        except Exception:
            pass  # No loading detection available

        time.sleep(2)

        # Step 6: Get data from panVaule panel
        try:
            panel = wait.until(EC.presence_of_element_located(
                (By.ID, "ContentPlaceHolder1_panVaule")
            ))
            return panel.get_attribute("innerHTML")
        except Exception as e:
            raise FetchError(f"無法獲取 panVaule 資料面板: {e}")

    def _get_full_data(self) -> pd.DataFrame:
        """Fetch all export order data: daily-cached .xls download, then parse."""
        path = self._xls_path()
        if not self._is_today(path):
            if os.path.exists(path):
                os.remove(path)
            self._download_xls(path)
        return self._parse_xls_grid(path)

    def _parse_commodity(self, symbol: str) -> str:
        """Parse commodity code from symbol.

        Symbol format: just commodity code (e.g., "化學品", "資訊與通信產品")
        """
        if symbol not in self.VALID_COMMODITIES:
            raise FetchError(
                f"找不到商品代號 '{symbol}'。可用的商品代號:\n{self.VALID_COMMODITIES}"
            )
        return symbol

    @staticmethod
    def _rename_region_columns(df: pd.DataFrame, commodity: str) -> None:
        """Rename columns from 'commodity_region' to just 'region'."""
        rename_map = {f"{commodity}_{region}": region for region in REGION_NAMES}
        df.rename(columns=rename_map, inplace=True)

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        """Fetch export order data for a specific commodity.

        Args:
            symbol: Commodity code (商品代號), e.g., "化學品", "資訊與通信產品"
            start: Start date (YYYY-MM-DD), optional
            end: End date (YYYY-MM-DD), optional
            sub_field: Not used for this source
            frequency: Not used for this source

        Returns:
            DataFrame with DatetimeIndex and columns = ['美國', '日本', '中國大陸及香港', '東協', '歐洲', '其他地區']
        """
        if not _HAS_DEPS:
            raise FetchError(
                "webdriver-manager 未安裝。"
                "請執行: uv pip install webdriver-manager selenium"
            )

        df_full = self._get_full_data_cached()
        if df_full.empty:
            raise FetchError("無法取得 MOEA 資料")

        # Parse and validate commodity code
        commodity = self._parse_commodity(symbol)

        # Build the list of region columns for this commodity
        region_cols = [f"{commodity}_{region}" for region in REGION_NAMES]

        # Check that all region columns exist
        missing_cols = [c for c in region_cols if c not in df_full.columns]
        if missing_cols:
            available_commodities = set()
            for col in df_full.columns:
                comm = "_".join(col.rsplit("_", 1)[0:-0] if "_" not in col else [col.rpartition("_")[0]])
                # Extract commodity from "commodity_region" format
                parts = col.rsplit("_", 1)
                if len(parts) == 2 and parts[0] in self.VALID_COMMODITIES:
                    available_commodities.add(parts[0])

            raise FetchError(
                f"找不到商品 '{symbol}' 的地區資料。"
                f"可用的商品代號:\n{sorted(available_commodities)}"
            )

        # Extract columns for all regions
        df = df_full[region_cols].copy()

        # Rename columns to region names only (without commodity prefix)
        self._rename_region_columns(df, commodity)

        # Filter by date range if specified
        df = _filter_by_date(df, start, end)

        # Drop rows with all NaN values
        df = df.dropna(how="all")

        if df.empty:
            raise FetchError(f"在指定日期範圍內找不到 '{symbol}' 的資料")

        return df

    def batch_fetch(
        self,
        symbols: list[str],
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> dict[str, pd.DataFrame]:
        """Fetch data for multiple commodities in one browser session.

        Args:
            symbols: List of commodity codes, e.g., ["化學品", "電子產品"]
            start: Start date (YYYY-MM-DD), optional
            end: End date (YYYY-MM-DD), optional
            sub_field: Not used for this source
            frequency: Not used for this source

        Returns:
            Dict mapping commodity to DataFrame with DatetimeIndex and region columns.
        """
        if not _HAS_DEPS:
            raise FetchError(
                "webdriver-manager 未安裝。"
                "請執行: uv pip install webdriver-manager selenium"
            )

        df_full = self._get_full_data_cached()
        results = {}

        for symbol in symbols:
            commodity = self._parse_commodity(symbol)

            region_cols = [f"{commodity}_{region}" for region in REGION_NAMES]

            missing_cols = [c for c in region_cols if c not in df_full.columns]
            if missing_cols:
                raise FetchError(
                    f"找不到商品 '{symbol}' 的地區資料。"
                )

            df = df_full[region_cols].copy()
            self._rename_region_columns(df, commodity)

            df = _filter_by_date(df, start, end)

            df = df.dropna(how="all")

            if df.empty:
                raise FetchError(f"在指定日期範圍內找不到 '{symbol}' 的資料")

            results[symbol] = df

        return results
