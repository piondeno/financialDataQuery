# Investing.com 獲取數據詳細流程

以下是完整且詳細的從 Investing.com 取得 CDS 等金融數據的方式，以 Bank of America 5-year CDS 為例。

## 1. 確定 API 端點

透過 Playwright 攔截網路請求，找到的實際資料 API：

```
GET /api/financialdata/{instrument_id}/historical/chart/
```

完整 URL：

```
https://api.investing.com/api/financialdata/1201819/historical/chart/?interval=P1D&pointscount=160&period=MAX
```

## 2. 必要參數

| 參數 | 說明 | 必填 |
|------|------|------|
| `pointscount` | 數據點數量（搭配 `period=MAX` 時可回傳全部歷史） | **必填** |
| `interval` | 數據間隔（ISO 8601 Duration） | 建議 |
| `period` | 時間範圍 | 可選 |

### Interval 選項

| 值 | 說明 | 適用時間範圍 |
|----|------|------|
| `PT30M` | 30分鐘 | 1週 |
| `PT5H` | 5小時 | 1個月 |
| `P1D` | 每日 | 1天 ~ 1年 |
| `P1W` | 每週 | 1年 |
| `P1M` | 每月 | 5年 ~ 最長 |

### Period 選項

| 值 | 說明 |
|----|------|
| `P1W` | 1週 |
| `P1M` | 1個月 |
| `P3M` | 3個月 |
| `P6M` | 6個月 |
| `P1Y` | 1年 |
| `MAX` | 最長 |

### 完整請求參數對應

| 時間範圍 | Interval | Period | Pointscount |
|---------|----------|--------|-------------|
| 1天 | `P1D` | (不填) | `160` |
| 1週 | `PT30M` | `P1W` | `160` |
| 1個月 | `PT5H` | `P1M` | `160` |
| 3個月 | `P1D` | `P3M` | `160` |
| 6個月 | `P1D` | `P6M` | `160` |
| 1年 | `P1W` | `P1Y` | `160` |
| 全部歷史 | `P1D` / `P1W` / `P1M` | `MAX` | `160` |

## 3. 必要 Headers

```python
headers = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    "Referer": "https://hk.investing.com/rates-bonds/bank-of-america-cds-5-year-usd",
    "Accept": "application/json, text/plain, */*",
}
```

**關鍵步驟**：在請求 API 之前，必須先請求主頁面以取得 Cloudflare 繞過的 cookies。否則 API 會返回 403/500。

## 4. Response 格式

```json
{
  "data": [
    [1783382400000, 54.08, 54.08, 53.88, 53.88, 0, 0],
    [1783296000000, 54.24, 54.24, 53.88, 53.88, 0, 0],
    ...
  ],
  "events": []
}
```

每筆數據格式：`[timestamp_ms, open, high, low, close, volume, extra]`

| 欄位 | 說明 |
|------|------|
| `timestamp_ms` | Unix 毫秒時間戳 |
| `open` | 開盤價 |
| `high` | 最高價 |
| `low` | 最低價 |
| `close` | 關閉價 |
| `volume` | 成交量（CDS 通常為 0） |
| `extra` | 額外欄位（通常為 0） |

## 5. 數據獲取限制

- 單次請求 `pointscount` 上限 160，超過會返回 500
- **`period=MAX` 可突破 160 點限制**：加入此參數後 API 會回傳全部歷史資料（實測 US CDS 日線可達 4000+ 筆，自 2008 年起）
- API 有 rate limit，建議請求間隔 1-2 秒

## 6. 完整 Python 腳本

```python
import cloudscraper
import json
from datetime import datetime

def fetch_investing_chart(instrument_id, interval="P1D", period=None, pointscount="160"):
    """
    從 Investing.com 獲取歷史圖表數據
    
    Args:
        instrument_id: 標的 ID（如 BofA 5Y CDS = 1201819）
        interval: 數據間隔（P1D=日線, P1W=週線, P1M=月線）
        period: 時間範圍（P3M, P6M, P1Y, MAX 等）
        pointscount: 數據點數量（上限 160）
    
    Returns:
        dict: {"data": [...], "events": [...]}
    """
    scraper = cloudscraper.create_scraper(
        browser={'browser': 'chrome', 'platform': 'linux', 'desktop': True},
        delay=10,
    )
    
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
        "Referer": "https://hk.investing.com/rates-bonds/bank-of-america-cds-5-year-usd",
        "Accept": "application/json, text/plain, */*",
    }
    
    # Step 1: 先請求主頁面取得 cookies（繞過 Cloudflare）
    page_url = f"https://hk.investing.com/rates-bonds/bank-of-america-cds-5-year-usd"
    scraper.get(page_url, headers=headers, timeout=30)
    
    # Step 2: 請求 API
    base = "https://api.investing.com/api/financialdata"
    url = f"{base}/{instrument_id}/historical/chart/"
    
    params = {"interval": interval, "pointscount": pointscount, "period": period or "MAX"}
    
    resp = scraper.get(url, headers=headers, params=params, timeout=15)
    
    if resp.status_code != 200:
        raise Exception(f"API returned {resp.status_code}: {resp.text[:200]}")
    
    return resp.json()

# 使用範例
result = fetch_investing_chart(1201819, interval="P1M", period="MAX", pointscount="160")

for item in result["data"][:5]:
    date = datetime.fromtimestamp(item[0] / 1000).strftime('%Y-%m-%d')
    print(f"{date}: O={item[1]:.2f} H={item[2]:.2f} L={item[3]:.2f} C={item[4]:.2f}")
```

## 7. 查找 Instrument ID 的方式

### 方法一：從 HTML 提取

使用 cloudscraper 請求主頁面，在 HTML 中搜尋 `instrumentId`：

```python
import cloudscraper, re

scraper = cloudscraper.create_scraper(browser={'browser': 'chrome', 'platform': 'linux', 'desktop': True})
html = scraper.get("https://hk.investing.com/rates-bonds/bank-of-america-cds-5-year-usd").text

# 第一個 instrumentId 通常是目標標的
match = re.search(r'"instrumentId"\s*:\s*(\d+)', html)
print(match.group(1))  # 1201819
```

### 方法二：從 Playwright 攔截

在頁面載入時攔截 API 請求，URL 中即包含 instrument ID：

```
https://api.investing.com/api/financialdata/1201819/historical/chart/
```

### 方法三：已知標的 ID

| 標的 | ID |
|------|-----|
| Bank of America 5Y CDS (USD) | 1201819 |

## 8. 注意事項

- **Cloudflare 保護**：Investing.com 使用 Cloudflare 防爬蟲，必須使用 cloudscraper 或類似工具繞過
- **Cookie 依賴**：API 請求前必須先請求主頁面取得 cookies
- **Rate Limit**：API 有防爬限制，建議請求間隔 1-2 秒
- **Pointscount 限制**：單獨使用時上限 160，搭配 `period=MAX` 時可回傳全部歷史資料
- **Legal**：此方法涉及逆向工程 API，僅供個人研究使用
- **API 可能變更**：API 端點和參數可能隨 Investing.com 前端更新而改變，需定期檢查
