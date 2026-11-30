from abc import ABC
import os
import shutil
import tempfile
import time
from datetime import date
import pandas as pd
from financial_data_query.base import DataSourceFetcher, _filter_by_date
from financial_data_query.constants import MONTH_FORMAT
from financial_data_query.errors import FetchError
from financial_data_query.browser_utils import _create_uc_driver, _make_chrome_options, _check_uc_installed

try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.keys import Keys
except ImportError:
    uc = None
    By = None
    WebDriverWait = None
    EC = None
    Keys = None

# Daily .xls cache directory. /tmp is auto-cleared on reboot; the mtime
# freshness check below additionally guarantees daily freshness on machines
# that never reboot.
XLS_CACHE_DIR = "/tmp/financial_data_query"

# Max seconds to wait for Chrome to finish writing the downloaded .xls
_DOWNLOAD_TIMEOUT_SECONDS = 30


class NdcFetcher(DataSourceFetcher, ABC):
    """Base class for NDC (國家發展委員會) data sources.

    Data acquisition (since 2026-11-30, replaced HTML table scraping):
    1. If a .xls downloaded TODAY exists at {XLS_CACHE_DIR}/{source_name}.xls,
       parse it locally — no browser needed.
    2. Otherwise: delete the stale .xls, open the page with
       undetected-chromedriver, perform the select-all / time-slider /
       month-range interactions, click the page's "下載.xls" link
       (<a ng-click="download_xls()">, JS-triggered — no href), wait for
       Chrome to write the file, then move it to the canonical path.
    3. Parse with pd.read_excel(engine="calamine").
       NOTE: the site's SheetJS-generated .xls CANNOT be read by xlrd
       ("Workbook corruption"); python-calamine reads it fine.

    FAIL FAST: if the download fails or the file cannot be parsed, raise
    FetchError. There is intentionally NO fallback to HTML table scraping.

    The parsed full table is additionally cached in-memory (per-process) so
    repeated queries within one process never touch disk or the browser.

    NOTE: This base class's _interact_page is DESIGNED SPECIFICALLY for
    tw_eco's page structure (3 indicator groups, each with its own 全選
    button). tw_pmi overrides _interact_page (single 全選 button).
    Do NOT modify the base class logic assuming it applies to both sources.
    """

    base_url: str = ""
    # Per-process in-memory cache: keyed by source_name (tw_eco / tw_pmi)
    _full_table_cache: dict = {}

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

    def _get_full_table_cached(self) -> pd.DataFrame:
        if self.source_name not in self._full_table_cache:
            self._full_table_cache[self.source_name] = self._get_full_table()
        return self._full_table_cache[self.source_name]

    def _get_full_table(self) -> pd.DataFrame:
        path = self._xls_path()
        if not self._is_today(path):
            if os.path.exists(path):
                os.remove(path)
            self._download_xls(path)
        return self._parse_xls(path)

    # ------------------------------------------------------------------
    # Browser download
    # ------------------------------------------------------------------

    def _create_driver(self, download_dir: str):
        options = _make_chrome_options()
        options.add_experimental_option("prefs", {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
        })
        return _create_uc_driver(options)

    def _download_xls(self, dest_path: str) -> None:
        """Open the page, load all data, click 下載.xls, move file to dest_path."""
        os.makedirs(XLS_CACHE_DIR, exist_ok=True)
        tmp_dir = tempfile.mkdtemp(prefix=f"{self.source_name}_", dir=XLS_CACHE_DIR)
        driver = self._create_driver(tmp_dir)
        try:
            driver.get(self.base_url)
            WebDriverWait(driver, 30).until(
                lambda d: d.execute_script("return window.angular") is not None
            )
            time.sleep(3)
            self._interact_page(driver)
            downloaded = self._wait_download(tmp_dir)
            shutil.move(downloaded, dest_path)
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"NDC download failed: {e}") from e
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
        raise FetchError("下載.xls 失敗：等待瀏覽器下載逾時")

    def _interact_page(self, driver) -> None:
        """Load all historical data on tw_eco's page, then click 下載.xls.

        IMPORTANT: This method is SPECIFIC to tw_eco's page structure
        (https://index.ndc.gov.tw/n/zh_tw/data/eco/index#/).
        It uses 3 hard-coded xpaths that correspond to tw_eco's 3 indicator
        groups (領先/同時/落後). These xpaths DO NOT exist on tw_pmi's page
        (TwPmiFetcher overrides this method).

        Steps:
        1. Click "select all indicators" checkbox for each of 3 groups
        2. Drag the time slider to the far right (PAGE_DOWN x10)
        3. Set month range to full year (Jan 1 - Dec 12)
        4. Click the "下載.xls" link to trigger the browser download

        The export reflects the CURRENT page selection: without these
        interactions the .xls only contains the default 12 months and the
        default indicators. Verified 2026-11-30: after the interactions the
        export contains the full history (1960-01 onward) and all 25 columns.
        """
        xpaths = [
            "/html/body/div[3]/div/div[2]/div[1]/div[1]/a",
            "/html/body/div[3]/div/div[2]/div[1]/div[4]/a",
            "/html/body/div[3]/div/div[2]/div[1]/div[7]/a",
        ]
        for xpath in xpaths:
            btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            btn.click()
            time.sleep(1)

        slider_handle = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, ".ui-slider-handle.ui-corner-all.ui-state-default")
            )
        )
        slider_handle.click()
        time.sleep(0.5)

        for _ in range(10):
            slider_handle.send_keys(Keys.PAGE_DOWN)
            time.sleep(0.3)

        month_start = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//a[contains(@title, '月 起') and contains(text(), '1')]")
            )
        )
        month_start.click()
        time.sleep(0.5)

        month_end = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//a[contains(@title, '月 迄') and contains(text(), '12')]")
            )
        )
        month_end.click()
        time.sleep(0.5)

        download_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//a[text()='下載.xls']"))
        )
        download_btn.click()

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def _parse_xls(self, path: str) -> pd.DataFrame:
        try:
            df = pd.read_excel(path, engine="calamine")
        except ImportError as e:
            raise FetchError(
                "python-calamine 未安裝。\n請執行: pip install financial-data-query[tw_ndc]"
            ) from e
        except Exception as e:
            raise FetchError(f"無法解析 {path}: {e}") from e
        return self._normalize(df)

    def _normalize(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize a raw exported table into (month-end index, numeric cols).

        The .xls export layout:
        - First column: month strings like "2025-11" (header cell is empty)
        - A subheader row with NaN first column and "原始數值" values
        - Some numeric columns are comma-formatted strings ("30,982,521.00")
        """
        if df.empty:
            raise FetchError("表格為空")

        first_col = df.columns[0]
        df[first_col] = df[first_col].astype(str).str.strip()
        df = df[df[first_col] != ""]
        df[first_col] = pd.to_datetime(df[first_col], format=MONTH_FORMAT, errors="coerce")
        df[first_col] = df[first_col] + pd.offsets.MonthEnd(0)
        df = df.dropna(subset=[first_col])
        df.set_index(first_col, inplace=True)
        # Stable index name: the raw export's first-column header is empty
        # ("Unnamed: 0"), and the old HTML table's was "年月". Consumers that
        # reset_index() must not depend on the page header, so name it "date"
        # — consistent with the JSON output and other sources (investing_pmi).
        df.index.name = "date"

        for col in df.columns:
            s = df[col]
            if not pd.api.types.is_numeric_dtype(s):
                # strip thousands separators before numeric conversion
                # (pandas 3 string columns have `str` dtype, not `object`)
                s = s.astype(str).str.replace(",", "", regex=False).str.strip()
            df[col] = pd.to_numeric(s, errors="coerce")

        df = df.dropna(how="all")
        df = df[~df.index.duplicated(keep="first")]
        if df.empty:
            raise FetchError("表格無有效資料")

        return df

    # ------------------------------------------------------------------
    # Query interface
    # ------------------------------------------------------------------

    def _match_column(self, symbol: str, df: pd.DataFrame) -> str:
        """Match a symbol to a column in the full table.

        Supports exact match and prefix match for composite columns.
        E.g., "化學品" matches "化學品_美國", "客戶存貨" matches "客戶存貨(%)".

        BUG FIX (2026-08-03): Previously used exact match only: `if symbol in df.columns`.
        This caused cold-start failures for symbols with `(` suffix:
          - Symbol `客戶存貨` vs column `客戶存貨(%)` → NOT matched → FetchError
          - Symbol `領先指標綜合指數` vs column `領先指標綜合指數(點)` → NOT matched → FetchError

        Returns:
            Column name if matched, None if no match (caller should raise FetchError).
        """
        for c in df.columns:
            # Supports: exact match, `_` prefix (moea: 化學品_美國), `(` suffix (tw_pmi: 客戶存貨(%))
            if c == symbol or c.startswith(symbol + "_") or c.startswith(symbol + "("):
                return c
        return None

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        _check_uc_installed(self.source_name)
        df_full = self._get_full_table_cached()
        matched_col = self._match_column(symbol, df_full)
        if matched_col is None:
            raise FetchError(
                f"找不到指標 '{symbol}'。可用的指標: {list(df_full.columns)}"
            )
        df = df_full[[matched_col]].copy()
        df = df.rename(columns={matched_col: "value"})
        df = _filter_by_date(df, start, end)
        return df

    def batch_fetch(
        self,
        symbols: list[str],
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> dict[str, pd.DataFrame]:
        _check_uc_installed(self.source_name)
        df_full = self._get_full_table_cached()
        results = {}
        for symbol in symbols:
            matched_col = self._match_column(symbol, df_full)
            if matched_col is None:
                raise FetchError(
                    f"找不到指標 '{symbol}'。可用的指標: {list(df_full.columns)}"
                )
            df = df_full[[matched_col]].copy()
            df = df.rename(columns={matched_col: "value"})
            df = _filter_by_date(df, start, end)
            results[symbol] = df
        return results


class TwEcoFetcher(NdcFetcher):
    """景氣指標及燈號 (tw_eco) — uses base class _interact_page as-is.

    Page structure: 3 groups of indicators (領先/同時/落後), each with its own 全選 button.
    """

    source_name = "tw_eco"
    _default_unit = "index_pts"
    base_url = "https://index.ndc.gov.tw/n/zh_tw/data/eco/index#/"


class TwPmiFetcher(NdcFetcher):
    """製造業採購經理人指數 (tw_pmi) — overrides _interact_page only.

    tw_pmi's page structure is fundamentally different from tw_eco:
    - tw_eco: 3 groups of indicators (領先/同時/落後), each with its own 全選 button
    - tw_pmi: 1 group of indicators, 1 全選 button; the export contains ALL
      16 columns (12 raw + 4 季調值) after clicking 全選 once. The 4 季調值
      sub-tabs do NOT need to be clicked separately.

    The 下載.xls link and the slider/month-range controls are IDENTICAL on
    both pages, so only the 全選 step differs and _download_xls/_parse_xls
    are shared. Verified 2026-11-30: full export = 179 rows (2012-07 onward)
    x 16 columns.

    If the NDC website changes its DOM structure in the future, BOTH this
    method and the base class _interact_page may need updating.
    Test both sources after any change.
    """

    source_name = "tw_pmi"
    _default_unit = "pct"
    base_url = "https://index.ndc.gov.tw/n/zh_tw/data/PMI#/"

    def _interact_page(self, driver) -> None:
        """Load all historical data on tw_pmi's page, then click 下載.xls.

        OPERATIONAL STEPS FOR tw_pmi:
        1. Wait for Angular to load (done by _download_xls before this call)
        2. Wait for and click the single 全選 button: //a[text()='全選']
        3. Adjust time slider: click handle + PAGE_DOWN x10
        4. Set month range: 1月 ~ 12月
        5. Click 下載.xls (same link as tw_eco)
        """
        WebDriverWait(driver, 30).until(
            EC.element_to_be_clickable((By.XPATH, "//a[text()='全選']"))
        )
        select_all = driver.find_element(By.XPATH, "//a[text()='全選']")
        select_all.click()
        time.sleep(2)

        slider_handle = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, ".ui-slider-handle.ui-corner-all.ui-state-default")
            )
        )
        slider_handle.click()
        time.sleep(0.5)

        for _ in range(10):
            slider_handle.send_keys(Keys.PAGE_DOWN)
            time.sleep(0.3)

        month_start = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//a[contains(@title, '月 起') and contains(text(), '1')]")
            )
        )
        month_start.click()
        time.sleep(0.5)

        month_end = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.XPATH, "//a[contains(@title, '月 迄') and contains(text(), '12')]")
            )
        )
        month_end.click()
        time.sleep(0.5)

        download_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//a[text()='下載.xls']"))
        )
        download_btn.click()
