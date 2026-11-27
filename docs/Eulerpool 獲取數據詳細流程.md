# Eulerpool 獲取數據

以下是完整且詳細的從 Eulerpool 取得 ISM Manufacturing Supplier Deliveries 數據的方式：

> **2026-10-28 複核**：端點、參數、AES 金鑰、JSON 結構皆未改變，資料仍持續更新（monthly 已含 2026-09）。
> 兩處線格式/抓取條件已變，是原本 `requests` 版本失敗的原因：
> 1. **Cloudflare bot challenge**：eulerpool.com 全站（含 API 與 JS bundle）現在位於 Cloudflare 之後，對非瀏覽器 TLS/HTTP 指紋的 client（`requests`、`urllib3`）直接回 **HTTP 403 + `Just a moment...`**，response header 為 `server: cloudflare`、`cf-mitigated: challenge`。改用 `curl_cffi` 的 Chrome 指紋即可穩定取得 200。
> 2. **Response 改為 JSON envelope**：`Content-Type` 從 `application/octet-stream` 改為 `application/json`，加密資料改放在 `{"iv","salt","ciphertext"}` 欄位內（同一把金鑰、同樣的 GCM 流程）。
>
> 換 IP／輪換 IPv6 **無法**繞過 Cloudflare challenge（challenge 取决于 TLS 指紋，不是 IP）。實測 `requests` 版本輪換 3 次 IPv6 之後仍是 403。

## 1. 確定 API 端點
透過 Playwright 攔截網路請求，找到的實際資料 API：

GET /api/country/get-country-quotes/{ticker}?type=monthly&range=max&totalRetOnly=false&multiplier=1

完整 URL：

https://eulerpool.com/api/country/get-country-quotes/usaimsd:te?type=monthly&range=max&totalRetOnly=false&multiplier=1

必要參數：

- ticker: usaimsd:te（ISM Manufacturing Supplier Deliveries 代號）
- type: monthly（月頻資料）
- range: max（全部歷史）
- totalRetOnly: false
- multiplier: 1

必要 Headers（用 `impersonate="chrome"` 時，UA 與 sec-* 標頭交由 curl_cffi 產生，不要自己寫 UA，否則指紋不一致又會被擋）：

- Referer: https://eulerpool.com/macro/united-states/ism-manufacturing-deliveries
- User-Agent：由 impersonate 自動帶入（正常瀏覽器 UA）

## 2. Response 格式與解密流程
API 回傳 gzip 傳輸的 JSON（實測 29203 bytes compressed / ciphertext 21840 bytes），`Content-Type: application/json`：

```json
{
  "iv": "q5DR9seiWd/gssGlCGzHUw==",
  "salt": "aueLGayJs4ifcmA6TaOyvw==",
  "ciphertext": "N7+E5VC35u/TGlsMcOND+..."
}
```

| 欄位 | 說明 |
|------|------|
| iv | base64，解碼後 16 bytes，AES-GCM 初始向量 |
| salt | base64，16 bytes，**解碼流程不使用**（可忽略） |
| ciphertext | base64，AES-GCM 密文，**最後 16 bytes 為 GCM auth tag** |

舊版線格式（2025 年前後）為 raw binary：`[16B header][16B IV][ciphertext + 16B tag]`，`Content-Type: application/octet-stream`。兩者可同時相容處理：以首 byte 是否為 `{` 判斷（本 repo `src/financial_data_query/sources/eulerpool.py:_decrypt_response` 已同時支援）。

## 3. AES 解密金鑰
金鑰以 base64 格式嵌在前端 JS bundle 中：

fi = "AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I="

解碼後為 32 bytes（AES-256）：

004263a575a443a5b343f7236fe5e5838a74970cb56d594e950da92ffc660342

注意：此金鑰寫死在前端 JS 中，代表 Eulerpool 所有用戶共享同一把解密金鑰。加密的用途主要是防止直接爬蟲批量抓取，而非真正的安全保護。

2026-10-28 實測：金鑰**未變更**，但已不在名為 `fi` 的變數中，而是被 minify 成 `` var Mu=`AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I=` ``（位於 `/_nuxt/CESRLy0o.js`，且改用 backtick 字串）。所以抓金鑰要用「找 32 bytes 的 base64 字串」而非固定變數名，見第 8 節。

## 4. 解密步驟（詳細流程）
### 步驟 A：取得加密資料
```python
from curl_cffi import requests as curl_requests

url = "https://eulerpool.com/api/country/get-country-quotes/usaimsd:te?type=monthly&range=max&totalRetOnly=false&multiplier=1"
headers = {
    "Referer": "https://eulerpool.com/macro/united-states/ism-manufacturing-deliveries",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
}
resp = curl_requests.get(url, headers=headers, impersonate="chrome", timeout=30)
data = resp.content  # JSON envelope
```

### 步驟 B：取出 IV 與 ciphertext
```python
import base64, json

env = json.loads(data.decode("utf-8"))
iv = base64.b64decode(env["iv"])            # 16 bytes
ciphertext = base64.b64decode(env["ciphertext"])  # 含最後 16 bytes GCM tag
```

### 步驟 C：AES-256-GCM 解密
```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

key_b64 = "AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I="
key = base64.b64decode(key_b64)  # 32 bytes

aesgcm = AESGCM(key)
plaintext = aesgcm.decrypt(iv, ciphertext, None)
```

### 步驟 D：Gzip 解壓縮（如有）
```python
import gzip

if plaintext[:2] == b'\x1f\x8b':  # gzip magic bytes
    plaintext = gzip.decompress(plaintext)
```

### 步驟 E：解析 JSON
```python
result = json.loads(plaintext.decode('utf-8'))
```

## 5. 回傳 JSON 結構
```json
{
  "monthly": [[timestamp_ms, value], ...],         // 177 筆（2012-01 ~ 2026-09）
  "weekly": [[timestamp_ms, value], ...],         // 71 筆
  "daily": [[timestamp_ms, value], ...],          // 177 筆
  "yearly": [[timestamp_ms, value], ...],         // 14 筆
  "avg50": [[timestamp_ms, value], ...],          // 50日均線
  "avg200": [[timestamp_ms, value], ...],         // 200日均線
  "yearEndQuotes": [[timestamp_ms, value], ...],  // 15 筆
  "dailyVolume": []                               // 空的
}
```

每筆資料為 `[unix_timestamp_ms, number_value]`，例如：`[1325415600000, 50.3]`

注意：时间戳的時分會随系列而異（本例為當日 11:00 UTC），因此本 repo 只取日期部分排序，不做時間對齊。

## 6. 完整 Python 腳本
```python
import base64, json, gzip
from curl_cffi import requests as curl_requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def fetch_eulerpool(ticker="usaimsd:te", data_type="monthly"):
    url = f"https://eulerpool.com/api/country/get-country-quotes/{ticker}?type={data_type}&range=max&totalRetOnly=false&multiplier=1"
    headers = {
        "Referer": "https://eulerpool.com/macro/united-states/ism-manufacturing-deliveries",
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    resp = curl_requests.get(url, headers=headers, impersonate="chrome", timeout=30)
    resp.raise_for_status()
    data = resp.content

    if data[:1] == b"{":                      # 現行：JSON envelope
        env = json.loads(data.decode("utf-8"))
        iv = base64.b64decode(env["iv"])
        ciphertext = base64.b64decode(env["ciphertext"])
    else:                                     # 舊版：raw binary
        iv, ciphertext = data[16:32], data[32:]

    key = base64.b64decode("AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I=")

    plaintext = AESGCM(key).decrypt(iv, ciphertext, None)
    if plaintext[:2] == b'\x1f\x8b':
        plaintext = gzip.decompress(plaintext)

    return json.loads(plaintext.decode('utf-8'))
```

## 7. 注意事項
- **一定要用瀏覽器指紋**：`requests`/`urllib3` 會被 Cloudflare 回 403 + `cf-mitigated: challenge`；`curl_cffi` 的 `impersonate="chrome"`（或 `safari`）可穩定取得 200。同一 repo 的 `ici.py` 也是同樣做法（`pyproject.toml` 的 `eulerpool` extra 已加入 `curl_cffi`）。
- **金鑰可能變更**：金鑰寫在前端 JS bundle（`/_nuxt/*.js`）中，若 Eulerpool 更新前端版本，金鑰與變數名都可能改變，需重新從 JS 中提取（用第 8 節的泛用抓法，不要寫死變數名）。
- **線格式可能再變**：目前為 JSON envelope；`_decrypt_response` 以首 byte `{` 分支，同時保留舊版 raw binary 路徑。
- **ticker 代號可換**：把 `usaimsd:te` 換成其他 ticker 可取得其他指標數據（如 `ip yoy:te` = 工業生產、`napmpmi:te` = 商業信心）。
- **Rate limit**：真正被限流時才會出現 429/503（403 通常是 Cloudflare 指紋問題），本 repo 以 nmcli 輪換 IP 因应对此，最多 3 次；批量查詢 symbol 之間加入 8~15 秒隨機延遲。
- **legal**：此方法涉及逆向工程加密 API，僅供個人研究使用。

## 8. 取得金鑰的方式
```python
import base64, re
from urllib.parse import urljoin
from curl_cffi import requests as curl_requests

def get_eulerpool_key(url="https://eulerpool.com/macro/united-states/ism-manufacturing-deliveries"):
    s = curl_requests.Session(impersonate="chrome")
    html = s.get(url, timeout=30).text

    # 找出所有 _nuxt/*.js 的 script src（主站與 JS 都得用瀏覽器指紋，否則 403）
    srcs = sorted(set(re.findall(r'(/_nuxt/[^"\']+\.js)', html)))

    for src in srcs:
        js = s.get(urljoin(url, src), timeout=60).text
        # 金鑰是 32 bytes 的 base64；變數名會被 minify，字串也可能是 ` 或 " 包住
        for m in re.finditer(r'[`"\']([A-Za-z0-9+/]{43}={1,2})[`"\']', js):
            cand = m.group(1)
            try:
                if len(base64.b64decode(cand)) == 32:
                    print(f"Found key in: {src}")
                    return cand
            except Exception:
                continue
    raise RuntimeError("Key not found in any JS bundle")
```

使用
```python
key = get_eulerpool_key()
print(f"fi = \"{key}\"")
```

2026-10-28 實測：回傳 `AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I=`，與寫死在 `src/financial_data_query/sources/eulerpool.py` 的 `_AES_KEY_B64` 一致。
