# CFTC 期貨持倉分佈報告 (`"cftc"`)

CFTC Commitments of Traders (COT) 報告，統計各期貨市場按交易者類別的持倉分佈。免 API key，免瀏覽器。

資料來源: https://publicreporting.cftc.gov
資料範圍: Disaggregated/TFF 自 2006-06；Legacy 自 1986-01
更新頻率: 每週（數據取自週二，週五 15:30 ET 發布）

## Symbols

Symbol 為 CFTC 的 `contract_market_name`（大寫英文）。合約數量數百個，以下列出常用者。

> **搜尋完整清單：**
> ```python
> from financial_data_query.sources.cftc_cot import search_contracts
> search_contracts("GOLD")              # 搜尋 Disaggregated 報告
> search_contracts("EURO", dataset="tff_fut")  # 搜尋 TFF 報告
> ```

### 貴金屬 / 能源 / 農產品 / 金屬（Disaggregated 報告）

| Symbol | 合約 | 交易所 |
|--------|------|--------|
| `GOLD` | 黃金 | COMEX |
| `SILVER` | 白銀 | COMEX |
| `PLATINUM` | 鉑金 | NYMEX |
| `PALLADIUM` | 鈀金 | NYMEX |
| `COPPER` | 銅 | COMEX |
| `CRUDE OIL, LIGHT SWEET-WTI` | WTI 原油 | ICE Futures Europe |
| `CRUDE OIL, BRENT` | 布蘭特原油 | NYMEX |
| `WTI FINANCIAL CRUDE OIL` | WTI 金融原油 | NYMEX |
| `NAT GAS` | 天然氣 | NYMEX |
| `GASOLINE RBOB` | RBOB 汽油 | NYMEX |
| `HEATING OIL` | 取暖油 | NYMEX |
| `CORN` | 玉米 | CBOT |
| `WHEAT-SRW` | 軟紅冬小麥 | CBOT |
| `WHEAT-HRW` | 硬紅冬小麥 | CBOT |
| `SOYBEANS` | 大豆 | CBOT |
| `SOYBEAN OIL` | 豆油 | CBOT |
| `SOYBEAN MEAL` | 豆粕 | CBOT |
| `COTTON NO. 2` | 棉花 | ICE |
| `SUGAR NO. 11` | 原糖 | ICE |
| `COCOA` | 可可 | ICE |
| `COFFEE C` | 咖啡 | ICE |
| `LIVE CATTLE` | 活牛 | CME |
| `FEEDER CATTLE` | 育成牛 | CME |
| `LEAN HOGS` | 瘦豬 | CME |

### 金融期貨（TFF 報告，自動路由）

| Symbol | 合約 | 交易所 |
|--------|------|--------|
| `EURO FX` | 歐元兌美元 | CME |
| `JPY` | 日元兌美元 | CME |
| `BRITISH POUND` | 英鎊兌美元 | CME |
| `SWISS FRANC` | 瑞士法郎 | CME |
| `AUSTRALIAN DOLLAR` | 澳元 | CME |
| `CANADIAN DOLLAR` | 加元 | CME |
| `MEXICAN PESO` | 墨西哥披索 | CME |
| `CHINESE YUAN` | 離岸人民幣 | CME |
| `NEW ZEALAND DOLLAR` | 紐元 | CME |
| `US DOLLAR INDEX` | 美元指數期貨 | ICE |
| `US T-BOND` | 美國長期國債 | CBOT |
| `US T-NOTE` | 美國中期國債 | CBOT |
| `ULTRA T-BOND` | 超長期國債 | CBOT |
| `10-YR NOTE` | 10 年期國債 | CBOT |
| `5-YR NOTE` | 5 年期國債 | CBOT |
| `2-YR NOTE` | 2 年期國債 | CBOT |
| `FED FUNDS` | 聯邦基金 | CME |
| `S&P 500` | S&P 500 | CME |
| `NASDAQ 100` | NASDAQ 100 | CME |
| `DOW JONES IND AVG` | 道瓊工業指數 | CME |
| `RUSSELL 2000` | 羅素 2000 | CME |
| `VIX` | VIX 波動率 | CBOE |

## 報告類型（frequency 參數）

不指定 `frequency` 時自動路由：商品→Disaggregated，金融→TFF，fallback→Legacy。

| frequency 值 | 報告 | 適用市場 |
|-------------|------|---------|
| `disagg_fut` | Disaggregated Futures Only | 農產品、能源、金屬 |
| `disagg_comb` | Disaggregated Futures+Options Combined | 同上 |
| `tff_fut` | Traders in Financial Futures Only | 匯率、利率、股指 |
| `tff_comb` | TFF Futures+Options Combined | 同上 |
| `legacy_fut` | Legacy Futures Only | 全部（較粗分類） |
| `legacy_comb` | Legacy Futures+Options Combined | 全部 |

### 各報告的差異與選擇指南

**核心差別在於交易者分類的粒度：**

| | Legacy | Disaggregated | TFF |
|---|---|---|---|
| 分類數 | 2 類 | 4 類 | 4 類 |
| 投機者 | `Non-Commercial`（混合） | `Managed Money`（純投機基金/CTA） | `Leveraged Funds`（對沖基金） |
| 避險者 | `Commercial`（混合） | `Producer/Merchant`（產業避險） | `Asset Manager`（機構配置） |
| 中間商 | 無區分 | `Swap Dealers`（銀行/做市） | `Dealer/Intermediary`（交易商） |
| 其他 | 無區分 | `Other Reportables` | `Other Reportables` |
| 歷史起點 | 1986-01 | 2006-06 | 2006-06 |
| 涵蓋市場 | 全部 | 僅實體商品 | 僅金融期貨 |

**為什麼 Disaggregated 比 Legacy 有用：**

Legacy 把投機基金和大型避險者混在同一個 `Non-Commercial` 類別中。例如一家 CTA 做空 10 萬口黃金（投機行為），在 Legacy 裡可能被歸為 Commercial（因為它同時有避險業務），導致 Non-Commercial 數字失真。Disaggregated 將 Managed Money（純投機）單獨拆出，才能準確判斷「投機資金是否過度擁擠」。

**選擇建議：**

| 目的 | 用哪個 |
|------|--------|
| 判斷投機資金是否極端（最常見用途） | Disaggregated → 看 `managed_money` |
| 看產業避險方向 | Disaggregated → 看 `producer` |
| 金融期貨持倉分析 | TFF → 看 `leveraged_funds` |
| 需要 2006 年以前的歷史 | Legacy（唯一選擇） |
| 快速粗看多空比（不需要細分類） | Legacy 夠用 |
| 分析投機行為（排除期權干擾） | Futures Only |
| 看完整市場參與度（含期權） | Combined |

**Futures Only vs Futures+Options Combined 的差別：**

- **Futures Only**：僅統計期貨合約持倉。
- **Combined**：期貨 + 選擇權持倉。期權被轉換為等值期貨（買權→多倉，賣權→空倉），因此 OI 和持倉數字都較大。

例：某基金持有黃金期貨多單 10,000 口 + 看漲期權等值 3,000 口 + 看跌期權等值 1,000 口：
- Futures Only 報告：Long 10,000
- Combined 報告：Long 12,000（10,000 + 3,000 − 1,000）

實際影響：黃金 Combined OI 比 Futures Only 高約 50%（期權佔比大）。

**90% 的持倉分析場景用 Futures Only**，因為：
1. 投機基金的主动方向性決策主要通過期貨表達
2. 期權多為被動避險或靜態對沖，會稀釋方向性訊號
3. 期權 delta 轉換引入噪音，影響歷史百分位的一致性

## 回傳欄位

### Disaggregated 報告

| 欄位 | 說明 |
|------|------|
| `open_interest` | 總未平仓合約數（單位：口） |
| `managed_money_long` / `_short` / `_spread` | 投機基金（對沖基金、CTA）持倉 |
| `producer_long` / `_short` | 產業避險者（生產商/加工商/用戶）持倉 |
| `swap_dealer_long` / `_short` / `_spread` | 掉期交易商持倉 |
| `other_reportable_long` / `_short` / `_spread` | 其他可報告交易者持倉 |
| `nonreportable_long` / `_short` | 不可報告（小額）交易者持倉 |

### TFF 報告

| 欄位 | 說明 |
|------|------|
| `open_interest` | 總未平仓合約數（單位：口） |
| `leveraged_funds_long` / `_short` / `_spread` | 對沖基金 / 槓桿基金持倉 |
| `asset_manager_long` / `_short` / `_spread` | 資產管理人 / 機構投資者持倉 |
| `dealer_intermediary_long` / `_short` / `_spread` | 交易商 / 中介持倉 |
| `other_reportable_long` / `_short` / `_spread` | 其他可報告交易者持倉 |
| `nonreportable_long` / `_short` | 不可報告交易者持倉 |

### Legacy 報告

| 欄位 | 說明 |
|------|------|
| `open_interest` | 總未平仓合約數（單位：口） |
| `noncommercial_long` / `_short` / `_spread` | 投機者持倉（≈ Managed Money） |
| `commercial_long` / `_short` | 避險者持倉（≈ Producer + Swap Dealer） |
| `nonreportable_long` / `_short` | 不可報告交易者持倉 |

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 日期 `YYYY-MM-DD`（按報告日篩選） |
| `frequency` | 報告類型（見上表），不指定則自動路由 |
| `sub_field` | 指定單一欄位名稱（如 `"managed_money_long"`） |

## 使用範例

```python
from financial_data_query import query

# 查詢黃金 Managed Money 持倉（自動路由到 Disaggregated）
result = query("cftc", "GOLD", start="2020-01-01")

# 查詢歐元期貨持倉（自動路由到 TFF）
result = query("cftc", "EURO FX", start="2025-01-01")

# 強制使用 Legacy 報告
result = query("cftc", "GOLD", start="2020-01-01", frequency="legacy_fut")

# 使用 Futures+Options Combined 報告
result = query("cftc", "GOLD", start="2025-01-01", frequency="disagg_comb")

# 只取 Managed Money 淨多欄位
result = query("cftc", "GOLD", start="2025-01-01", sub_field="managed_money_long")

# 批量查詢多個合約
result = query("cftc", ["GOLD", "SILVER", "COPPER"], start="2025-01-01")

# DataFrame 輸出
df = query("cftc", "GOLD", start="2020-01-01", output="dataframe")

# 搜尋可用合約名稱
from financial_data_query.sources.cftc_cot import search_contracts
print(search_contracts("GOLD"))
print(search_contracts("NAT GAS", dataset="disagg_fut"))
print(search_contracts("JPY", dataset="tff_fut"))
```

## 持倉分析要點

- **極端持倉判斷**：計算 `managed_money_long - managed_money_short`，與歷史比較取百分位
- **擁擠交易信號**：Managed Money 淨持倉 > 90th 或 < 10th percentile → 反轉風險升高
- **產業對沖方向**：Producer 大量淨空 = 產業看空（賣出避險）；大量淨多 = 產業看多
- **Futures Only vs Combined**：分析投機行為用 Futures Only（較純粹）；看完整市場用 Combined
- **Concentration**：Long Format 報告含最大 4/8 家集中度，但本 source 未包含（需直接呼叫 API）

## 注意事項

- Symbol 必須是 CFTC 的 `contract_market_name`（大寫英文），不是 Yahoo/TradingView 代號
- 自動路由順序：Disaggregated → TFF → Legacy（找不到時依序嘗試）
- 每次查詢會抓取該合約的完整歷史（同一程序內有記憶體快取避免重複下載）
- 無需安裝額外依賴（僅用 `requests`）
- Socrata API 無需 token，但有 rate limit（正常使用不會觸發）
- 報告數據為每週更新，非日頻
