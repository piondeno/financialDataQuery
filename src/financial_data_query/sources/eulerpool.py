import base64
import gzip
import json
import random
import subprocess
import time

import pandas as pd
from curl_cffi import requests as curl_requests
from curl_cffi.requests.exceptions import RequestException
from financial_data_query.base import DataSourceFetcher, validate_symbol, _retry_fetch
from financial_data_query.errors import FetchError

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except ImportError:
    raise ImportError(
        "Eulerpool requires the 'cryptography' package. "
        "Install with: pip install financial-data-query[eulerpool]"
    )

_HOSTNAME = "eulerpool.com"
_BASE_URL = f"https://{_HOSTNAME}/api/country/get-country-quotes"
_BLOCKED_STATUS_CODES = {403, 429, 503}

_AES_KEY_B64 = "AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I="

# eulerpool.com 位於 Cloudflare 之後，並對非瀏覽器 TLS/HTTP 指紋（requests、
# urllib3）直接回 HTTP 403 + "Just a moment..."（cf-mitigated: challenge）。
# 因此必須用 curl_cffi 的 Chrome 指紋發送請求（同 ici.py 的做法）。
_IMPERSONATE = "chrome"

_SYMBOL_MAP = {
    "ism_mfg_deliveries": "usaimsd:te",
    "ism_mfg_business_activity": "usaii:te",
    "ism_mfg_new_orders": "usaimno:te",
    "ism_mfg_employment": "usaie:te",
    "ism_mfg_supplier_deliveries": "usaimsd:te",
    "ism_mfg_inventory": "usaimi:te",
    "ism_mfg_prices": "usaimpr:te",
    "ism_svc_business_activity": "usaisi:te",
    "ism_svc_new_orders": "usaisno:te",
    "ism_svc_employment": "usaise:te",
    "ind_production_yoy": "ip yoy:te",
    "business_confidence": "napmpmi:te",
}

_FREQUENCY_MAP = {
    "daily": "daily",
    "weekly": "weekly",
    "monthly": "monthly",
    "yearly": "yearly",
}

def _rotate_ipv6(interface: str = "enp1s0") -> bool:
    """Rotate the temporary IPv6 address to get a new one from SLAAC.

    Disconnects and reconnects the network interface via nmcli,
    which triggers generation of a new temporary IPv6 address.
    No root required — uses NetworkManager's default polkit rules.

    Only useful against a genuine per-IP rate limit; Cloudflare's bot
    challenge is fingerprint-based and is not cleared by rotating IPs.
    """
    try:
        subprocess.run(
            ["nmcli", "device", "disconnect", interface],
            capture_output=True, timeout=10, check=True,
        )
        time.sleep(1)
        subprocess.run(
            ["nmcli", "device", "connect", interface],
            capture_output=True, timeout=10, check=True,
        )
        time.sleep(2)
        return True
    except Exception:
        return False


def _decrypt_response(data: bytes) -> str:
    """Decrypt Eulerpool AES-256-GCM encrypted response.

    兩種線格式（同一把靜態 AES-256 key；envelope 內 salt 未使用於解密）:
    1. JSON envelope (現行, Content-Type: application/json):
       {"iv": b64, "salt": b64, "ciphertext": b64}
       GCM auth tag 為 base64 ciphertext 的最後 16 bytes。
    2. Raw binary (舊版, Content-Type: application/octet-stream):
       [16B header][16B iv][ciphertext + 16B tag]。
    """
    if data[:1] == b"{":
        env = json.loads(data.decode("utf-8"))
        iv = base64.b64decode(env["iv"])
        ciphertext = base64.b64decode(env["ciphertext"])
    else:
        if len(data) < 32:
            raise FetchError("Response too short to contain encrypted data")
        iv = data[16:32]
        ciphertext = data[32:]
    key = base64.b64decode(_AES_KEY_B64)

    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(iv, ciphertext, None)

    if plaintext[:2] == b"\x1f\x8b":
        plaintext = gzip.decompress(plaintext)

    return plaintext.decode("utf-8")


class EulerpoolFetcher(DataSourceFetcher):
    """Eulerpool macroeconomic data.

    Fetches encrypted time series data from eulerpool.com via their
    AES-256-GCM encrypted API. Supports US ISM manufacturing/services
    indicators, industrial production, and business confidence.

    Data is fetched as full historical series (no date filtering on API side),
    so _fetches_full_data = True: disk cache stores all data, query layer
    filters by start/end on read.
    """

    source_name = "eulerpool"
    # 所有 ISM 指數共用 index_pts 單位
    _default_unit = "index_pts"
    _fetches_full_data = True

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        validate_symbol(symbol, _SYMBOL_MAP, self.source_name)

        ticker = _SYMBOL_MAP[symbol]
        data_type = _FREQUENCY_MAP.get(frequency, "monthly") if frequency else "monthly"

        url = f"{_BASE_URL}/{ticker}?type={data_type}&range=max&totalRetOnly=false&multiplier=1"
        # User-Agent 与其他 sec-* 標頭交由 impersonate="chrome" 產生，
        # 手寫 UA 會與 TLS 指紋不一致而再度觸發 Cloudflare challenge。
        headers = {
            "Referer": f"https://{_HOSTNAME}/macro/united-states/ism-manufacturing-deliveries",
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
        }

        max_ip_rotations = 3

        for attempt in range(max_ip_rotations + 1):
            try:
                resp = curl_requests.get(
                    url,
                    headers=headers,
                    impersonate=_IMPERSONATE,
                    timeout=30,
                )
            except RequestException as e:
                raise FetchError(f"Failed to fetch eulerpool data for '{symbol}': {e}") from e

            if resp.status_code in _BLOCKED_STATUS_CODES:
                if attempt < max_ip_rotations:
                    time.sleep(random.uniform(2, 5))
                    _rotate_ipv6()
                    continue
                raise FetchError(
                    f"Blocked by eulerpool (HTTP {resp.status_code}) "
                    f"after {max_ip_rotations} IP rotations for '{symbol}'"
                )

            resp.raise_for_status()

            if resp.status_code == 502:
                if attempt < max_ip_rotations:
                    time.sleep(random.uniform(2, 5))
                    _rotate_ipv6()
                    continue

            break

        try:
            json_str = _decrypt_response(resp.content)
            result = json.loads(json_str)
        except Exception as e:
            raise FetchError(f"Failed to decrypt/parse eulerpool response for '{symbol}': {e}") from e

        data_type_key = data_type
        if data_type_key not in result:
            raise FetchError(
                f"No '{data_type_key}' data in response for '{symbol}'. "
                f"Available keys: {list(result.keys())}"
            )

        records = result[data_type_key]
        if not records:
            raise FetchError(f"Empty '{data_type_key}' data for '{symbol}'")

        dates = pd.to_datetime([r[0] for r in records], unit="ms")
        values = pd.Series([r[1] for r in records], index=dates)

        df = values.to_frame()
        df.columns = ["value"]
        df = df.sort_index()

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
        for i, symbol in enumerate(symbols):
            if i > 0:
                delay = random.uniform(8, 15)
                time.sleep(delay)
            results[symbol] = self.fetch(
                symbol, start=start, end=end, sub_field=sub_field, frequency=frequency
            )
        return results
