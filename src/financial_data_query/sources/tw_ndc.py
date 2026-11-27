from abc import ABC
import io
import re
import time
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


class NdcFetcher(DataSourceFetcher, ABC):
    """Base class for NDC (國家發展委員會) data sources.

    Fetches data via browser automation (undetected-chromedriver) by:
    1. Opening the NDC website
    2. Clicking "select all" and sliding to load all historical data
    3. Switching to table view and parsing the HTML table

    The full table is cached in-memory (per-process) to avoid re-opening
    the browser for subsequent queries within the same process.

    NOTE: This base class's _get_full_table and _interact_page are DESIGNED
    SPECIFICALLY for tw_eco's page structure. tw_pmi overrides _get_full_table
    because its page structure is fundamentally different (see TwPmiFetcher docstring).
    Do NOT modify the base class logic assuming it applies to both sources.
    """

    base_url: str = ""
    # Per-process in-memory cache: keyed by source_name (tw_eco / tw_pmi)
    _full_table_cache: dict = {}

    def _get_full_table_cached(self) -> pd.DataFrame:
        if self.source_name not in self._full_table_cache:
            self._full_table_cache[self.source_name] = self._get_full_table()
        return self._full_table_cache[self.source_name]

    def _parse_table(
        self,
        html: str,
        symbol: str | None = None,
        start: str | None = None,
        end: str | None = None,
    ) -> pd.DataFrame:
        dfs = pd.read_html(io.StringIO(html))
        if not dfs:
            raise FetchError("無法解析表格: HTML 中找不到表格")

        df = dfs[0]
        if df.empty:
            raise FetchError("表格為空")

        first_col = df.columns[0]
        df[first_col] = df[first_col].astype(str).str.strip()
        df = df[df[first_col] != ""]
        df[first_col] = pd.to_datetime(df[first_col], format=MONTH_FORMAT, errors="coerce")
        df[first_col] = df[first_col] + pd.offsets.MonthEnd(0)
        df = df.dropna(subset=[first_col])
        df.set_index(first_col, inplace=True)

        for col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df = df.dropna(how="all")
        df = df[~df.index.duplicated(keep="first")]
        if df.empty:
            raise FetchError("表格無有效資料")

        if symbol:
            if symbol not in df.columns:
                raise FetchError(
                    f"找不到指標 '{symbol}'。可用的指標: {list(df.columns)}"
                )
            df = df[[symbol]]

        df = _filter_by_date(df, start, end)

        return df

    def _interact_page(self, driver) -> str:
        """Simulate user interaction to load all historical data.

        IMPORTANT: This method is SPECIFIC to tw_eco's page structure
        (https://index.ndc.gov.tw/n/zh_tw/data/eco/index#/).
        It uses 3 hard-coded xpaths that correspond to tw_eco's 3 indicator
        groups (領先/同時/落後). These xpaths DO NOT exist on tw_pmi's page.

        Steps:
        1. Click "select all indicators" checkbox for each of 3 groups
        2. Drag the time slider to the far right (PAGE_DOWN x10)
        3. Set month range to full year (Jan 1 - Dec 12)
        4. Switch to table view
        5. Return the table HTML

        BUG (2026-08-10): The base class _get_full_table calls this method
        for BOTH tw_eco and tw_pmi. tw_pmi overrides _get_full_table to
        avoid this. Do NOT change _get_full_table to be generic.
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

        table_view = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "table__view"))
        )
        table_view.click()
        time.sleep(3)

        tables = driver.find_elements(By.TAG_NAME, "table")
        for table in tables:
            table_html = table.get_attribute("outerHTML")
            if table_html and "<tbody>" in table_html:
                return table_html
        raise FetchError("找不到包含資料的表格")

    def _create_driver(self):
        options = _make_chrome_options()
        return _create_uc_driver(options)

    # NOTE: This _get_full_table is DESIGNED for tw_eco only.
    # The xpath at ~line 164 (/html/body/div[3]/.../div[1]/a) only exists on
    # tw_eco's page. TwPmiFetcher overrides this entire method.
    # If you need to add another NDC source, subclass and override _get_full_table.
    def _get_full_table(self) -> pd.DataFrame:
        driver = self._create_driver()
        try:
            driver.get(self.base_url)
            WebDriverWait(driver, 30).until(
                lambda d: d.execute_script("return window.angular") is not None
            )
            time.sleep(3)
            # This xpath is SPECIFIC to tw_eco's page structure.
            # On tw_pmi, this xpath does NOT exist → TimeoutException.
            WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable((By.XPATH, "/html/body/div[3]/div/div[2]/div[1]/div[1]/a"))
            )
            table_html = self._interact_page(driver)
            return self._parse_table(table_html)
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"NDC fetch failed: {e}") from e
        finally:
            driver.quit()

    def _match_column(self, symbol: str, df: pd.DataFrame) -> str:
        """Match a symbol to a column in the full table.

        Supports exact match and prefix match for composite columns.
        E.g., "化學品" matches "化學品_美國", "客戶存貨" matches "客戶存貨(%)".

        BUG FIX (2026-08-03): Previously used exact match only: `if symbol in df.columns`.
        This caused cold-start failures for symbols with `(` suffix:
          - Symbol `客戶存貨` vs column `客戶存貨(%)` → NOT matched → FetchError
          - Symbol `領先指標綜合指數` vs column `領先指標綜合指數(點)` → NOT matched → FetchError
        The cache layer (Tier 2/3/double-check) already uses the same matching logic.
        Without this fix, the cache layer can serve warm queries, but cold-start (no cache)
        fails because the fetcher can't match the column.

        CRITICAL: The matching logic here MUST match the cache tier logic in __init__.py.
        All three use: `c == s or c.startswith(s + "_") or c.startswith(s + "(")`
        If you change one, you MUST change all three. Otherwise cold-start or warm-query
        will fail depending on which logic is outdated.

        Returns:
            Column name if matched, None if no match (caller should raise FetchError).
        """
        for c in df.columns:
            # Matching logic MUST be identical to __init__.py cache tier logic.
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
    """景氣指標及燈號 (tw_eco) — uses base class _get_full_table as-is.

    Page structure: 3 groups of indicators (領先/同時/落後), each with its own 全選 button.
    The base class's xpaths and _interact_page are designed for this page.
    """

    source_name = "tw_eco"
    _default_unit = "index_pts"
    base_url = "https://index.ndc.gov.tw/n/zh_tw/data/eco/index#/"


class TwPmiFetcher(NdcFetcher):
    source_name = "tw_pmi"
    _default_unit = "pct"
    base_url = "https://index.ndc.gov.tw/n/zh_tw/data/PMI#/"

    def _get_full_table(self) -> pd.DataFrame:
        """Override _get_full_table: tw_pmi's page structure is fundamentally different from tw_eco.

        WHY THIS OVERRIDE IS NEEDED:
        The base class _get_full_table calls _interact_page, which uses 3 hard-coded xpaths
        that only exist on tw_eco's page. On tw_pmi, all 3 xpaths return NOT_FOUND:

        | XPATH                                                    | tw_eco         | tw_pmi    |
        |----------------------------------------------------------|----------------|-----------|
        | /html/body/div[3]/.../div[1]/a                           | "全選" (領先)   | NOT_FOUND |
        | /html/body/div[3]/.../div[4]/a                           | "全選" (同時)   | NOT_FOUND |
        | /html/body/div[3]/.../div[7]/a                           | "全選" (落後)   | NOT_FOUND |

        PAGE STRUCTURE DIFFERENCES:
        - tw_eco: 3 groups of indicators (領先/同時/落後), each with its own 全選 button
        - tw_pmi: 1 group of indicators, 1 全選 button, single table with ALL 16 columns
          (12 raw + 4 季調值). The 4 季調值 sub-tabs do NOT need to be clicked separately;
          their data is already in the main table after clicking 全選 + switching to table view.

        FAILED ATTEMPT (2026-08-10): An earlier version tried to click 4 季調值 sub-tabs
        and return to the main tab before slider/month interaction. This failed because:
          1. Each sub-tab wait (10s timeout) accumulated 40s of wasted time
          2. Returning to main tab failed (element not found after tab switch)
        The correct approach: click 全選 once, adjust slider + month, switch to table view.

        OPERATIONAL STEPS FOR tw_pmi:
        1. Wait for Angular to load (window.angular is not None)
        2. Wait for and click the single 全選 button: //a[text()='全選']
        3. Adjust time slider: click handle + PAGE_DOWN x10
        4. Set month range: 1月 ~ 12月
        5. Switch to table view: #table__view
        6. Extract table HTML (same as tw_eco)

        SHARED ELEMENTS WITH tw_eco:
        - Slider handle: .ui-slider-handle.ui-corner-all.ui-state-default (same CSS)
        - Month range: //a[contains(@title, '月 起') and contains(text(), '1')] etc. (same xpath)
        - Table view: #table__view (same id)

        If the NDC website changes its DOM structure in the future, BOTH this method and
        the base class _interact_page may need updating. Test both sources after any change.
        """
        driver = self._create_driver()
        try:
            driver.get(self.base_url)
            WebDriverWait(driver, 30).until(
                lambda d: d.execute_script("return window.angular") is not None
            )
            time.sleep(3)
            # Wait for and click tw_pmi's single 全選 button
            WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable((By.XPATH, "//a[text()='全選']"))
            )
            select_all = driver.find_element(By.XPATH, "//a[text()='全選']")
            select_all.click()
            time.sleep(2)

            # Adjust slider to load all data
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

            # Set month range to full year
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

            # Switch to table view
            table_view = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.ID, "table__view"))
            )
            table_view.click()
            time.sleep(3)

            # Extract the data table HTML
            tables = driver.find_elements(By.TAG_NAME, "table")
            for table in tables:
                table_html = table.get_attribute("outerHTML")
                if table_html and "<tbody>" in table_html:
                    return self._parse_table(table_html)
            raise FetchError("找不到包含資料的表格")
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"NDC fetch failed: {e}") from e
        finally:
            driver.quit()


