# Eulerpool ISM 與宏觀指標 (`"eulerpool"`)

美國 ISM 製造業/服務業景氣指數、工業生產年增率、商業信心指數。免 API key，資料以 AES-256-GCM 加密回傳（由函式庫自動解密）。

## 安裝

```bash
pip install -e ".[eulerpool]"     # cryptography（解密）+ curl_cffi（瀏覽器指紋，繞過 Cloudflare）
```

## 支援商品

| Symbol | 說明 |
|--------|------|
| `ism_mfg_deliveries` | ISM 製造業 - 供應商交貨 |
| `ism_mfg_supplier_deliveries` | 同上（別名，相同數據） |
| `ism_mfg_business_activity` | ISM 製造業 - 商務活動 |
| `ism_mfg_new_orders` | ISM 製造業 - 新訂單 |
| `ism_mfg_employment` | ISM 製造業 - 就業 |
| `ism_mfg_inventory` | ISM 製造業 - 庫存 |
| `ism_mfg_prices` | ISM 製造業 - 價格 |
| `ism_svc_business_activity` | ISM 服務業 - 商務活動 |
| `ism_svc_new_orders` | ISM 服務業 - 新訂單 |
| `ism_svc_employment` | ISM 服務業 - 就業 |
| `ind_production_yoy` | 工業生產年增率 (YoY) |
| `business_confidence` | 商業信心指數 |

## 使用範例

```python
from financial_data_query import query

# 查詢 ISM 製造業供應商交貨（預設 monthly）
result = query("eulerpool", "ism_mfg_deliveries")

# 指定日期範圍
result = query("eulerpool", "ism_mfg_deliveries", start="2024-01-01", end="2024-12-31")

# 批量查詢多個 ISM 成分（自動加入 8~15 秒隨機延遲）
result = query("eulerpool", ["ism_mfg_deliveries", "ism_mfg_new_orders", "ism_mfg_employment"])

# 指定頻率（僅 monthly / weekly / daily 可用，預設 monthly）
result = query("eulerpool", "ism_mfg_deliveries", frequency="weekly")
```

## 回傳欄位

`date`（月，每月 1 日）, `value`（單位：index_pts，實際欄位名為 `value_index_pts`）

```python
result = query("eulerpool", "ism_mfg_deliveries", start="2026-05-01")
# result["ism_mfg_deliveries"][-1]
# {"date": "2026-09-01", "value_index_pts": 59.0}
```

## 注意事項

- 數值 **>50 = 擴張**（交貨加快），**<50 = 收縮**；為 ISM 景氣指數的判讀基準
- 資料範圍：2012 年至今，每月更新（實測最新到上個月）
- 本質上是**月度**資料：`frequency="weekly"`/`"daily"` 只是請 Eulerpool 重新 bucketing，不會提供更高解析度（實測 daily 筆數與 monthly 相同）
- `frequency="yearly"` **不適用**：API 會回空物件而拋 `FetchError`（`_FREQUENCY_MAP` 雖然有對應，但該端點的 yearly 請求無效）；需要年資料請用 `frequency="monthly"` 取得後自行 resample
- `eulerpool.com` 位於 Cloudflare 之後：一般 `requests`/`urllib3` 會被回 **HTTP 403 + `Just a moment...`**，必須以 `curl_cffi` 的 `impersonate="chrome"` 發送請求（實作已內建，使用上無需處理）
- 遇到 429/503 限流時會自動以 nmcli 輪換 IP（最多 3 次）；但 Cloudflare 的 bot challenge 與 IP 無關，換 IP 無法解決 403
- API 數據以 AES-256-GCM 加密，金鑰寫死在 Eulerpool 前端 JS bundle 中（全站共用）。若其前端更新導致解密失敗，需重新從 JS 提取金鑰，流程見 `docs/Eulerpool 獲取數據詳細流程.md`
- 批量查詢為避免限流，symbol 之間自動加入 8~15 秒隨機延遲，批量數量建議控制在個位数
