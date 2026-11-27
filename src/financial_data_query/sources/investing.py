import json
import os
import shutil
import subprocess
from urllib.parse import urlencode

import pandas as pd
import cloudscraper
from financial_data_query.base import DataSourceFetcher, validate_symbol
from financial_data_query.errors import FetchError

_BASE_URL = "https://www.investing.com"
_API_BASE = "https://api.investing.com/api/financialdata"
_CDS_PAGE = f"{_BASE_URL}/rates-bonds/world-cds"

# CloakBrowser stealth-browser fallback (browser-search skill).
# Plain HTTP clients (requests/cloudscraper) get Cloudflare 403 from
# api.investing.com (TLS/JS fingerprint block); a real stealth browser passes.
_CLOAK_DIR = "/home/piondeno/.agents/skills/browser-search/scripts/cloak"
_CLOAK_FETCH_SCRIPT = os.path.join(_CLOAK_DIR, "scripts", "investing-api-fetch.mjs")


def _node_bin() -> str:
    return shutil.which("node") or "/home/piondeno/.local/bin/node"


def _fetch_api_json_via_cloak(url: str, params: dict) -> dict:
    """Fetch the API JSON through CloakBrowser (stealth chromium).

    Launches cloak-script.mjs with a helper script that:
      1. loads the CDS page (Cloudflare-cleared session),
      2. runs an in-page fetch() of the API URL.
    stdout 末行 = {"ok": true, "data": {status, length, text}}
    """
    full_url = f"{url}?{urlencode(params)}"
    cmd = [
        _node_bin(),
        os.path.join(_CLOAK_DIR, "cloak-script.mjs"),
        "--script", _CLOAK_FETCH_SCRIPT,
        full_url,
        "--timeout", "120000",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise RuntimeError(f"cloak-script exit={proc.returncode}: {proc.stderr.strip()[:300]}")
    payload = None
    for line in reversed(proc.stdout.strip().splitlines()):
        line = line.strip()
        if line.startswith('{"ok"'):
            payload = json.loads(line)
            break
    if payload is None:
        raise RuntimeError(f"no JSON result in cloak-script stdout: {proc.stdout[-300:]}")
    if not payload.get("ok"):
        raise RuntimeError(f"cloak-script failed: {payload}")
    data = payload.get("data") or {}
    if data.get("status") != 200:
        raise RuntimeError(f"investing API HTTP {data.get('status')}")
    return json.loads(data["text"])

_SCRAPER = None

def _get_scraper():
    global _SCRAPER
    if _SCRAPER is not None:
        return _SCRAPER
    s = cloudscraper.create_scraper(
        browser={"browser": "chrome", "platform": "linux", "desktop": True}
    )
    try:
        s.get(
            _CDS_PAGE,
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
            timeout=30,
        )
    except Exception:
        pass
    _SCRAPER = s
    return _SCRAPER

_SYMBOL_MAP = {
    "us_cds_5y": 1115808,
    "uk_cds_5y": 1115185,
    "germany_cds_5y": 1202222,
    "france_cds_5y": 1158922,
    "italy_cds_5y": 1115161,
    "spain_cds_5y": 1115764,
    "japan_cds_5y": 1202238,
    "australia_cds_5y": 1116310,
    "canada_cds_5y": 1158920,
    "switzerland_cds_5y": 1202234,
    "china_cds_5y": 1199593,
    "india_cds_5y": 1202249,
    "south_korea_cds_5y": 1202230,
    "brazil_cds_5y": 1116031,
    "mexico_cds_5y": 1158921,
    "saudi_arabia_cds_5y": 1202245,
    "turkey_cds_5y": 1096486,
    "south_africa_cds_5y": 1202226,
    "indonesia_cds_5y": 1199594,
    "egypt_cds_5y": 1199592,
    "israel_cds_5y": 1202218,
    "bofa_cds_5y": 1201819,
    "goldman_sachs_cds_5y": 1201820,
    "morgan_stanley_cds_5y": 1201826,
    "citigroup_cds_5y": 1201822,
}

_INTERVAL_MAP = {
    "1d": "P1D",
    "daily": "P1D",
    "1w": "P1W",
    "weekly": "P1W",
    "1m": "P1M",
    "monthly": "P1M",
}

class InvestingFetcher(DataSourceFetcher):
    source_name = "investing"
    _default_unit = "bps"
    _fetches_full_data = True  # period=MAX 回傳全部歷史，fast-cache 模式

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        validate_symbol(symbol, _SYMBOL_MAP, self.source_name)
        instrument_id = _SYMBOL_MAP[symbol]
        scraper = _get_scraper()

        interval = _INTERVAL_MAP.get(frequency, "P1D") if frequency else "P1D"

        # period=MAX 是關鍵參數：不加的話 API 最多回傳 160 筆（約半年日線），
        # 加上後回傳全部歷史資料（實測 US CDS 日線可達 4000+ 筆，自 2008 年起）。
        # pointscount=160 必須保留，API 不給此參數或設太大會回傳 500；
        # 但只要 period=MAX 存在，API 就會回傳全部資料，不受 160 限制。
        params = {"interval": interval, "pointscount": "160", "period": "MAX"}

        url = f"{_API_BASE}/{instrument_id}/historical/chart/"

        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            "Referer": _CDS_PAGE,
            "Accept": "application/json, text/plain, */*",
        }

        try:
            resp = scraper.get(url, headers=headers, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
        except Exception as primary_err:
            # Cloudflare 403 (fingerprint block) → 改走 CloakBrowser stealth 抓取
            try:
                data = _fetch_api_json_via_cloak(url, params)
            except Exception as cloak_err:
                raise FetchError(
                    f"Failed to fetch investing.com data for '{symbol}' (ID={instrument_id}): "
                    f"cloudscraper={primary_err}; cloakbrowser={cloak_err}"
                ) from cloak_err

        chart_data = data.get("data", [])
        if not chart_data:
            raise FetchError(f"Empty data for '{symbol}'")

        _FIELD_MAP = {
            "open": 1, "high": 2, "low": 3, "close": 4,
        }
        col_idx = _FIELD_MAP.get(sub_field, 4) if sub_field else 4

        rows = []
        for row in chart_data:
            value = float(row[col_idx]) if len(row) > col_idx else None
            if value is None:
                continue
            rows.append({"timestamp": pd.to_datetime(row[0], unit="ms"), "value": value})

        df = pd.DataFrame(rows)
        df.set_index("timestamp", inplace=True)
        df = df.sort_index()

        if start:
            df = df[df.index >= pd.Timestamp(start)]
        if end:
            df = df[df.index <= pd.Timestamp(end)]

        return df
