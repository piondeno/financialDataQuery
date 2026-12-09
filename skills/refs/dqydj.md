# DQYDJ (`"dqydj"`)

S&P 500 估值比率，資料來源為 DQYDJ (https://dqydj.com) 各頁面內嵌的 HTML 資料表。
免 API key，免瀏覽器。

資料來源: https://dqydj.com/sp-500-ps-ratio/ （與同系列頁面）
資料範圍: `sp500_ps` 自 1946-01；P/E 與各收益率自 1871-01；皆到最新月份，頁面持續更新

## 安裝

基本安裝已包含（`requests` + `pandas.read_html`/`lxml`），無需額外依賴。

## 擷取方式

每個頁面把完整歷史放在 `<details>` 摺疊內的 `<table class="...">`，直接以
`pandas.read_html` 解析。**頁面頂部的圖表 SVG 是前端繪製的，靜態 HTML 中不存在，
也不含資料**，因此不走 SVG 擷取。

## Symbols

| Symbol | 說明 | 頻率 | 頁面 |
|--------|------|------|------|
| `sp500_ps` | S&P 500 本銷比 (Price/Sales) | 月 | `sp-500-ps-ratio` |
| `sp500_pe` | S&P 500 本益比 (Price/Earnings) | 月 | `sp-500-pe-ratio` |
| `sp500_div_yield` | S&P 500 殖利率 (Dividend Yield) | 月 | `sp-500-dividend-yield` |
| `sp500_earn_yield` | S&P 500 盈餘收益率 (Earnings Yield) | 月 | `sp-500-earnings-yield` |
| `sp500_ppe` | S&P 500 高峰盈餘本益比 (Price/Peak Earnings) | 月 | `sp-500-price-to-peak-earnings` |
| `sp500_peak_earn_yield` | S&P 500 高峰盈餘收益率 (Peak Earnings Yield) | 月 | `sp-500-peak-earnings-yield` |

## 回傳欄位

| 欄位 | 說明 |
|------|------|
| `value` | 該 symbol 的比率（收益率類為百分比數值，已去除 `%`） |
| `index_average` | 該月 S&P 500 月均點位 |
| `sales_per_share` | 滾動12月（TTM）每股營收（僅 `sp500_ps`） |
| `earnings_per_share` | 滾動12月每股盈餘（`sp500_pe`、`sp500_earn_yield`） |
| `dividend_per_share` | 滾動12月每股股息（`sp500_div_yield`） |
| `peak_earnings_per_share` | 高峰每股盈餘（PPE 兩個 symbol） |
| `cpi_peak_earnings_per_share`、`cpi_ppe`、`cpi_peak_earnings_yield` | CPI 調整版（PPE 兩個 symbol） |

用 `sub_field="欄位名"` 可只取其中一欄。

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 日期 `YYYY-MM-DD` |
| `sub_field` | 只回傳指定欄位（見上表） |

`frequency` 不適用（一律月頻）。

## 使用範例

```python
from financial_data_query import query

# S&P 500 本銷比（Shiller 數據沒有這個指標）
result = query("dqydj", "sp500_ps")

# 指定日期範圍
result = query("dqydj", "sp500_pe", start="2000-01-01")

# 批量查詢：同一頁面只下載/解析一次
result = query("dqydj", ["sp500_ps", "sp500_pe", "sp500_div_yield"])

# 只取每股營收
result = query("dqydj", "sp500_ps", sub_field="sales_per_share")
```

## 資料建構說明

- 每個頁面以 **1 天磁碟快取**存放於 `/tmp/financial_data_query/dqydj_<slug>.html`（當日有效），同日後續查詢不重新下載；解析結果另做程序內快取
- 日期欄（`MM-YYYY`）一律轉為**該月 1 日**
- 數值欄已去除 `$`、`,`、`%`、`+`、`†`（dqydj 的估計值記號）與 NBSP；`—` 視為缺值，該列會被丟掉
- 只取頁面中最大的那張表（>3 列），避免抓到版面用的小表

## 注意事項

- 數值是該月的**月均指數**與**滾動12月（TTM）**財務數據，不是月末點值；最新一列的營收/盈餘可能是 dqydj 向前延伸的估計
- 與 `multpl`（Shiller）交叉驗證：2026-08、2026-09 的 `sp500_pe` 與 `sp500_div_yield` 兩源數值一致（小數第二位內）；dqydj 還包含 Shiller 尚未發布的月份
- 本 source 的 `sp500_ps` 是專案中唯一的指數層級 P/S 來源（`multpl` 已移除該 symbol；Shiller 數據無 Sales 欄位）
- dqydj 另有年頻頁面（EPS、配息、payout ratio、年度報酬排名）、房價與 401(k)/IRA/HSA 限額，尚未納入本 source
