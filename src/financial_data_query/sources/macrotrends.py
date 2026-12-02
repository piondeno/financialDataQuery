"""Macrotrends.net data source.

Fetches daily economic/financial data from macrotrends.net via browser-based
Cloudflare bypass + in-page synchronous XHR to the site's JSON API.

Data acquisition flow:
1. If a cached JSON file for the pageId exists at
   {XLS_CACHE_DIR}/macrotrends_{pageId}.json and was written TODAY,
   parse it locally — no browser needed.
2. Otherwise: open the page with undetected-chromedriver, wait for the
   Cloudflare challenge to pass (table elements appear), then execute a
   synchronous XHR inside the verified page to fetch
   /economic-data/<pageId>/<freq> as JSON.
3. Save the raw JSON to the cache file, then parse into a DataFrame.

FAIL FAST: if the browser cannot pass Cloudflare or the API returns non-200,
raise FetchError. There is intentionally NO fallback.

NOTE: macrotrends.net has Cloudflare protection; headless Chrome is blocked.
Use xvfb-run or a virtual display when running in a headless environment.
"""

import json
import os
import time
from datetime import date

import pandas as pd

from financial_data_query.base import DataSourceFetcher, _filter_by_date, validate_symbol
from financial_data_query.constants import XLS_CACHE_DIR
from financial_data_query.errors import FetchError
from financial_data_query.browser_utils import _create_uc_driver, _make_chrome_options, _check_uc_installed

try:
    import undetected_chromedriver as uc
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:
    uc = None
    By = None
    WebDriverWait = None

# Known macrotrends.net pages: symbol -> (pageId, slug, freq, description)
_SYMBOL_MAP: dict[str, tuple[int, str, str, str]] = {
    "bb_high_yield_oas": (
        3006,
        "high-yield-spread",
        "DEFAULT",
        "ICE BofA BB & Lower High Yield OAS (1996–present, daily)",
    ),
    "ccc_high_yield_oas": (
        3094,
        "ccc-lower-high-yield-spread",
        "D",
        "ICE BofA CCC & Lower High Yield OAS (1996–present, daily)",
    ),
}

# Max seconds to wait for Cloudflare challenge to pass
_CLOUDFLARE_TIMEOUT = 120  # 40 * 3s as in the original period script


class MacrotrendsFetcher(DataSourceFetcher):
    """Macrotrends.net credit-spread and economic data (daily).

    Uses undetected-chromedriver to pass Cloudflare, then fetches data via
    in-page synchronous XHR to the site's JSON API endpoint.

    Results are cached on disk as raw JSON for 1 day (mtime check), so
    repeated queries within the same day never open a browser.
    """

    source_name = "macrotrends"
    _default_unit = "pct"

    # Per-process in-memory cache: keyed by pageId
    _json_cache: dict[int, list] = {}

    # ------------------------------------------------------------------
    # Daily JSON cache
    # ------------------------------------------------------------------

    @staticmethod
    def _cache_path(page_id: int) -> str:
        return os.path.join(XLS_CACHE_DIR, f"macrotrends_{page_id}.json")

    @staticmethod
    def _is_today(path: str) -> bool:
        """True if the file exists and was last modified today."""
        try:
            return date.fromtimestamp(os.path.getmtime(path)) == date.today()
        except OSError:
            return False

    def _load_cached_json(self, page_id: int) -> list | None:
        """Return cached JSON data list if fresh, else None."""
        path = self._cache_path(page_id)
        if not self._is_today(path):
            if os.path.exists(path):
                os.remove(path)
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            return payload.get("data")
        except (OSError, json.JSONDecodeError, KeyError):
            return None

    def _save_json_cache(self, page_id: int, payload: dict) -> None:
        os.makedirs(XLS_CACHE_DIR, exist_ok=True)
        path = self._cache_path(page_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f)

    # ------------------------------------------------------------------
    # Browser fetch
    # ------------------------------------------------------------------

    def _fetch_via_browser(self, page_id: int, slug: str, freq: str) -> list:
        """Open macrotrends page, pass Cloudflare, XHR the JSON API."""
        _check_uc_installed(self.source_name)
        options = _make_chrome_options()
        driver = _create_uc_driver(options)
        try:
            url = f"https://www.macrotrends.net/{page_id}/{slug}"
            driver.get(url)

            # Wait for Cloudflare challenge to pass: table elements appear
            # when the main document is fully rendered.
            deadline = time.time() + _CLOUDFLARE_TIMEOUT
            while time.time() < deadline:
                time.sleep(3)
                try:
                    table_count = driver.execute_script(
                        "return document.querySelectorAll('table').length;"
                    )
                    if table_count and table_count > 0:
                        break
                except Exception:
                    continue
            else:
                raise FetchError(
                    f"macrotrends {page_id}: Cloudflare 挑戰逾時（{_CLOUDFLARE_TIMEOUT}s）"
                )

            # Synchronous XHR inside the verified page to fetch JSON API
            js = (
                "const xhr = new XMLHttpRequest();"
                "xhr.open('GET', arguments[0], false);"
                "xhr.send();"
                "return xhr.status + '|||' + xhr.responseText;"
            )
            api_path = f"/economic-data/{page_id}/{freq}"
            raw = driver.execute_script(js, api_path)
            status_str, body = raw.split("|||", 1)
            if status_str != "200":
                raise FetchError(
                    f"macrotrends {page_id} API HTTP {status_str}"
                )
            payload = json.loads(body)
            return payload["data"]
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"macrotrends {page_id} fetch failed: {e}") from e
        finally:
            driver.quit()

    # ------------------------------------------------------------------
    # Data retrieval (cached → browser)
    # ------------------------------------------------------------------

    def _get_data(self, symbol: str) -> pd.DataFrame:
        """Return full DataFrame for a symbol, using cache or browser."""
        validate_symbol(symbol, _SYMBOL_MAP, self.source_name)
        page_id, slug, freq, _desc = _SYMBOL_MAP[symbol]

        # 1. In-memory cache (per-process)
        if page_id in self._json_cache:
            data = self._json_cache[page_id]
        else:
            # 2. Disk cache (1-day freshness)
            data = self._load_cached_json(page_id)
            if data is None:
                # 3. Browser fetch
                data = self._fetch_via_browser(page_id, slug, freq)
                # Save to disk cache for future queries today
                self._save_json_cache(page_id, {"data": data})
            self._json_cache[page_id] = data

        # Parse into DataFrame
        df = pd.DataFrame(data, columns=["Date", "value"])
        df["Date"] = pd.to_datetime(df["Date"], unit="ms")
        df.set_index("Date", inplace=True)
        df.index.name = "date"
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        df = df[~df.index.duplicated(keep="first")]
        df.sort_index(inplace=True)
        return df

    # ------------------------------------------------------------------
    # Query interface
    # ------------------------------------------------------------------

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        df = self._get_data(symbol)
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
        """Fetch multiple symbols, sharing a single browser session if needed."""
        # Validate all symbols first
        for s in symbols:
            validate_symbol(s, _SYMBOL_MAP, self.source_name)

        # Group by page_id to avoid redundant fetches
        page_ids_needed: set[int] = set()
        for s in symbols:
            page_ids_needed.add(_SYMBOL_MAP[s][0])

        # Check which need browser fetch (not in memory or disk cache)
        needs_browser = []
        for pid in page_ids_needed:
            if pid not in self._json_cache:
                if self._load_cached_json(pid) is None:
                    needs_browser.append(pid)

        # If multiple pages need browser, share one session
        if len(needs_browser) > 1:
            self._batch_fetch_browser(needs_browser)

        results = {}
        for s in symbols:
            df = self._get_data(s)
            df = _filter_by_date(df, start, end)
            results[s] = df
        return results

    def _batch_fetch_browser(self, page_ids: list[int]) -> None:
        """Fetch multiple pages in a single browser session."""
        _check_uc_installed(self.source_name)
        options = _make_chrome_options()
        driver = _create_uc_driver(options)
        try:
            for pid in page_ids:
                slug = freq = None
                for _sym, (p, s, f, _d) in _SYMBOL_MAP.items():
                    if p == pid:
                        slug, freq = s, f
                        break
                if slug is None:
                    continue

                url = f"https://www.macrotrends.net/{pid}/{slug}"
                driver.get(url)

                deadline = time.time() + _CLOUDFLARE_TIMEOUT
                while time.time() < deadline:
                    time.sleep(3)
                    try:
                        table_count = driver.execute_script(
                            "return document.querySelectorAll('table').length;"
                        )
                        if table_count and table_count > 0:
                            break
                    except Exception:
                        continue
                else:
                    raise FetchError(
                        f"macrotrends {pid}: Cloudflare 挑戰逾時（{_CLOUDFLARE_TIMEOUT}s）"
                    )

                js = (
                    "const xhr = new XMLHttpRequest();"
                    "xhr.open('GET', arguments[0], false);"
                    "xhr.send();"
                    "return xhr.status + '|||' + xhr.responseText;"
                )
                api_path = f"/economic-data/{pid}/{freq}"
                raw = driver.execute_script(js, api_path)
                status_str, body = raw.split("|||", 1)
                if status_str != "200":
                    raise FetchError(f"macrotrends {pid} API HTTP {status_str}")
                payload = json.loads(body)
                self._save_json_cache(pid, payload)
                self._json_cache[pid] = payload["data"]
        except FetchError:
            raise
        except Exception as e:
            raise FetchError(f"macrotrends batch fetch failed: {e}") from e
        finally:
            driver.quit()
