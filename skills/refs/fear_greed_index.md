# CNN 恐慌贪婪指数 (`"fearGreedIndex"`)

CNN Fear & Greed Index。直接调用 CNN 官方 dataviz JSON API（`https://production.dataviz.cnn.io/index/fearandgreed/graphdata`），無需解析 HTML。免 API key。

呼叫方式參考 https://github.com/rambda/fear-greed-index（需使用瀏覽器般的 headers，否則 CNN 回傳非 JSON）。

資料來源: https://www.cnn.com/markets/fear-and-greed
資料範圍: 歷史序列**最長約 5 年**（透過 date 參數端點 `graphdata/YYYY-MM-DD` 回溯），每日更新。CNN 僅保留約 6 年 rolling window

## Symbols

| Symbol | 說明 |
|--------|------|
| `current` | 當前快照（單列）：總分/評級、各期前值、七成分當前分數與評級 |
| `fear_greed` | 恐慌贪婪总指数歷史序列（`value` = 0–100 分數） |
| `market_volatility_vix` | 成分歷史：VIX 波動率（原始指標值，index_pts） |
| `market_momentum_sp500` | 成分歷史：S&P 500 對 125 日均線（原始點位） |
| `junk_bond_demand` | 成分歷史：垃圾債利差（原始利差，pct） |
| `stock_price_strength` | 成分歷史：股價強度（52 週高低比值，ratio） |
| `stock_price_breadth` | 成分歷史：股價廣度（McClellan 成交量總和指數，index_pts） |
| `put_call_options` | 成分歷史：看跌/看涨期權成交量比（ratio） |
| `safe_haven_demand` | 成分歷史：避险需求（股債 20 日報酬比，ratio） |
| `market_volatility_vix_50` | CNN 另附的替代序列（VIX 50） |
| `market_momentum_sp125` | CNN 另附的替代序列（SP125） |

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 日期格式 `YYYY-MM-DD`。歷史最長約 5 年；未指定 `start` 預設取最大可用窗口（~5 年），早於下限的 `start` 會被鉗制到下限 |

`sub_field` 可用於歷史序列選取 `value` 或 `rating`；`frequency` 不適用（僅日頻）。

## 使用範例

```python
from financial_data_query import query

# 當前總分與各成分拆解（單列快照）
result = query("fearGreedIndex", "current")

# 恐慌贪婪总指数歷史（0-100 分數）
result = query("fearGreedIndex", "fear_greed", start="2026-01-01")

# 成分原始指標（如 VIX）+ 評級
result = query("fearGreedIndex", "market_volatility_vix", start="2026-11-01")

# 批量查詢
result = query("fearGreedIndex", ["fear_greed", "junk_bond_demand"])
```

## 回傳欄位

- 歷史序列：`date`, `value`（依 symbol 附加 `value_score_0_100` / `value_index_pts` / `value_pct` / `value_ratio`）, `rating`（fear/greed 評級）
- `current`：`score_0_100`, `rating`, `previous_{close,1_week,1_month,1_year}_0_100`, `<成分>_score_0_100`, `<成分>_rating`

## 注意事項

- 免安裝額外依賴（僅使用核心 `requests`）
- 程序內快取：依解析後的日期窗口分鍵快取，同一次程序執行不重複抓取（跨程序不共享，重啟即失效）
- 歷史透過 date 參數端點回溯，最長約 5 年（CNN rolling window 限制）；早於 ~5 年的 `start` 會被鉗制到下限。需要 2011 年起的完整歷史請改用社群存檔（如 whit3rabbit/fear-greed-data，MIT）
- ⚠️ 成分 symbol 的 `value` 是該成分的**原始指標值**（VIX 點位、S&P 500 點位、垃圾債利差…），**非** 0–100 子分數；各成分的 0–100 子分數只在 `current` 快照以 `<成分>_score_0_100` 提供
- `rating` 欄位為該時點的 fear/greed 定性評級（`extreme fear` / `fear` / `neutral` / `greed` / `extreme greed`）
- CNN API 需瀏覽器般的 headers（User-Agent / Referer），fetcher 已內建
