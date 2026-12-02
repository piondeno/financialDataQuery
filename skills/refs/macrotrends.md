# Macrotrends.net 信用利差 (`"macrotrends"`)

Macrotrends.net 信用利差與經濟數據。使用瀏覽器通過 Cloudflare 驗證後，以頁內同步 XHR 取得 JSON API 資料（每日本地快取），需要 Chrome 瀏覽器。

資料來源: https://www.macrotrends.net/
資料範圍: 1996 至今，日頻更新

## Symbols

| Symbol | 說明 |
|--------|------|
| `bb_high_yield_oas` | ICE BofA BB & Lower 高收益債 OAS（信用利差） |
| `ccc_high_yield_oas` | ICE BofA CCC & Lower 高收益債 OAS（信用利差） |

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 日期格式 `YYYY-MM-DD` |

`sub_field` 和 `frequency` 不適用（僅提供日頻資料）。

## 使用範例

```python
from financial_data_query import query

# 查詢 BB 級高收益債信用利差
result = query("macrotrends", "bb_high_yield_oas")

# 指定日期範圍
result = query("macrotrends", "bb_high_yield_oas", start="2020-01-01", end="2024-12-31")

# 批量查詢（共用瀏覽器 session）
result = query("macrotrends", ["bb_high_yield_oas", "ccc_high_yield_oas"])
```

## 回傳欄位

`date`（日頻）, `value`（百分比，OAS 利差）

## 注意事項

- 首次查詢（或跨日後首次）會開啟瀏覽器通過 Cloudflare 驗證，再以 XHR 取得 JSON 資料，存於 `/tmp/financial_data_query/macrotrends_{pageId}.json`（以檔案修改日期判斷，僅當日有效；重開機自動清除）
- 同日之后的查詢直接讀本地 JSON 與記憶體快取，不會再開瀏覽器
- Macrotrends.net 有 Cloudflare 保護，headless Chrome 會被擋；無顯示器環境需用 `xvfb-run` 執行
- 下載失敗直接報錯，不會退回其他解析方式
- 批量查詢共用同一瀏覽器 session，不會重複開啟瀏覽器
