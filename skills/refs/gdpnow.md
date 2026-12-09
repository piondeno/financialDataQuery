# Atlanta Fed GDPNow (`"gdpnow"`)

GDPNow 模型對美國實質 GDP 的即時預測（nowcast）完整歷史。直接下載 Atlanta Fed 的
`GDPTrackingModelDataAndForecasts.xlsx`，組合工作表 **TrackingArchives**（已完成季度）
與 **TrackingHistory**（目前預測季度）為一張完整表。免 API key。

資料來源: https://www.atlantafed.org/cqer/research/gdpnow
資料範圍: 2014Q2 至今（2011Q3–2014Q1 的深層存檔在 `TrackingDeepArchives`，本來源未含）
更新頻率: 每月 6–7 次（週日，跟隨原始數據發布）

## 資料結構（重要）

每一列 = 一個「預測日期 (forecast_date)」對某「目標季度 (quarter)」的 nowcast。
- **index = `date`**：預測發布日期（GDPNow 每次更新的日期），非季度日期。
- **`quarter` 欄位**：該 nowcast 預測的目標季度，格式 `YYYYQn`（如 `2026Q4`）。

因此同一個季度的 nowcast 會隨多個預測日期演化（鋸齒狀），`quarter` 欄位用來區分。
`start`/`end` 篩選的是 **預測日期**，不是目標季度。

## Symbols

GDP 成分為年增率（季節調整年率，SAAR %）；淨出口/存貨為美元存量。

| Symbol | 說明 | 單位 |
|--------|------|------|
| `gdp_nowcast` | GDP Nowcast（headline 實質 GDP 年增率預估） | % |
| `pce` | 個人消費支出 (PCE) | % |
| `pce_goods` | PCE 商品 | % |
| `pce_services` | PCE 服務 | % |
| `gpdi` | 民間固定投資總額 (GPDI) | % |
| `fixed_investment` | 固定投資 | % |
| `business_fixed_investment` | 企業固定投資 / 非住宅 (Nonresidential) | % |
| `equipment` | 設備 | % |
| `ip_products` | 智慧財產產品 | % |
| `structures` | 結構（非住宅建築） | % |
| `residential` | 住宅投資 | % |
| `government` | 政府支出 | % |
| `federal` | 聯邦支出 | % |
| `state_local` | 州與地方支出 | % |
| `imports` | 進口 | % |
| `goods_imports` | 商品進口 | % |
| `services_imports` | 服務進口 | % |
| `exports` | 出口 | % |
| `goods_exports` | 商品出口 | % |
| `services_exports` | 服務出口 | % |
| `net_exports_current` | 淨出口（當季存量） | $Bil |
| `net_exports_previous` | 淨出口（前季存量） | $Bil |
| `change_net_exports` | 淨出口變動 | $Bil |
| `prev_change_inventories` | 前季民間存貨變動 | $Bil |
| `curr_change_inventories` | 當季民間存貨變動 | $Bil |
| `change_inventory_investment` | 存貨投資變動 | $Bil |
| `final_sales` | 最終銷售 | % |
| `final_sales_domestic` | 國內購買者最終銷售 | % |
| `final_sales_private_domestic` | 民間國內購買者最終銷售 | % |
| `bea_advance_estimate` | BEA 官方 GDP 初值（僅已完成季度） | % |
| `advance_estimate_date` | BEA 初值發布日（僅已完成季度） | date |
| `days_until_advance` | 距初值發布天數（僅已完成季度） | days |
| `forecast_error` | GDPNow 最終預測 vs BEA 初值誤差（僅已完成季度） | % |
| `data_releases` | 該次更新所納入的數據發布（僅已完成季度） | text |

呼叫格式：`{"source":"gdpnow","symbols":["gdp_nowcast"]}`

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 篩選**預測日期**，格式 `YYYY-MM-DD` |

`sub_field` 和 `frequency` 不適用。

## 使用範例

```python
from financial_data_query import query

# 目前季度的 GDP Nowcast 演化（最近 3 個月）
result = query("gdpnow", "gdp_nowcast", start="2026-09-01")

# 某季度的 PCE 成分 nowcast
result = query("gdpnow", "pce", start="2026-01-01", end="2026-12-31")

# 回傳 DataFrame（含 quarter 欄位可區分目標季度）
df = query("gdpnow", "gdp_nowcast", output="dataframe")
q4 = df[df["quarter"] == "2026Q4"]

# 預測準確度：GDPNow 最終預測 vs BEA 初值誤差
err = query("gdpnow", "forecast_error")
```

## 回傳欄位

`date`（預測日期）, `quarter`（目標季度 `YYYYQn`）, `value`（依 symbol 附加單位 suffix，如 `value_pct` / `value_usd_billion`）

## 注意事項

- 需要 `pip install financial-data-query[gdpnow]`（python-calamine）。
- **1 天磁碟快取**：`/tmp/financial_data_query/gdpnow.xlsx`，同日後續查詢不重新下載；解析後的合併表另做程序內記憶體快取。
- 淨出口/存貨的**存量**欄位基準年不同（TrackingArchives 為 2009 年美元、TrackingHistory 為 2017 年美元），跨已完成/目前季度的存量值不可直接比較；年增率成分與 GDP Nowcast 則一致可比。
- `bea_advance_estimate` / `forecast_error` / `days_until_advance` / `advance_estimate_date` / `data_releases` 僅已完成季度有值，目前季度會自動略過這些列。
- 2011Q3–2014Q1 的深層存檔（`TrackingDeepArchives`）未納入本來源。
