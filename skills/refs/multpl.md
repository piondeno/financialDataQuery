# Multpl (`"multpl"`)

S&P 500 估值與歷史數據，資料來源為 Shiller ie_data.xls（Robert Shiller 學術數據集）。
免 API key，免瀏覽器。

資料來源: https://shillerdata.com/
資料範圍: 1871 年至今，每月更新

## 安裝

基本安裝已包含（`xlrd` 已在依賴中），無需額外依賴。

## Symbols

| Symbol | 說明 | 頻率 | 備註 |
|--------|------|------|------|
| `sp500_ps` | S&P 500 本銷比 (Price to Sales) | — | ❌ 不可用（Shiller 數據無 Sales 欄位） |
| `sp500_div_yield` | S&P 500 殖利率 (Dividend Yield) | 月 | D/P × 100 |
| `sp500_pe` | S&P 500 本益比 (PE Ratio) | 月 | P/E（滾動12月盈餘） |
| `shiller_pe` | Shiller 本益比 (CAPE) | 月 | 直接取自 CAPE 欄 |
| `sp500_earn_yield` | S&P 500 盈餘收益率 (Earnings Yield) | 月 | E/P × 100 |
| `sp500_price` | S&P 500 歷史價格 (Historical Prices) | 月 | 名目指數點 |
| `sp500_earn_growth` | S&P 500 盈餘成長率 (Earnings Growth) | 季 | 滾動12月盈餘 YoY，季末取值 |

## 回傳欄位

| 欄位 | 說明 |
|------|------|
| `value` | 數值（百分比欄位已去除 % 符號，回傳純數值） |

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 日期 `YYYY-MM-DD` |

`sub_field`、`frequency` 不適用（單一 value 欄位，頻率由 symbol 決定）。

## 使用範例

```python
from financial_data_query import query

# 查詢 S&P 500 本益比
result = query("multpl", "sp500_pe")

# 查詢 Shiller PE
result = query("multpl", "shiller_pe", start="2000-01-01")

# 指定日期範圍
result = query("multpl", "sp500_div_yield", start="2020-01-01", end="2024-12-31")

# 批量查詢
result = query("multpl", ["sp500_pe", "shiller_pe", "sp500_div_yield"])
```

## 資料建構說明

- 所有數據來自 Shiller `ie_data.xls`（GoDaddy CDN 託管），下載的 `.xls` 以 **1 天磁碟快取**存放於 `/tmp/financial_data_query/multpl.xls`（當日有效），同日後續查詢不重新下載，解析結果另做程序內快取
- `sp500_pe`、`sp500_div_yield`、`sp500_earn_yield` 由原始 P/D/E 欄計算
- `sp500_earn_growth` 為滾動12月盈餘的 YoY 變化率，僅在季末取值（因盈餘數據本質為季報插值）
- `sp500_ps`（Price-to-Sales）無法從 Shiller 數據取得，查詢時拋出 FetchError

## 注意事項

- 盈餘(E)和股息(D)為季報數據線性插值成月度，非真實月度數據
- `sp500_earn_growth` 回傳為百分比數值（例：9.22 表示 9.22%）
- 近期月份的盈餘/股息可能為空值（等待季報公布），已自動過濾
