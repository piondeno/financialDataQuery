# Financial Data Query

Python 金融資料查詢函式庫，提供統一介面查詢不同資料來源的金融數據，預設回傳 JSON 格式方便 AI 模型使用。

## 安裝

```bash
pip install -e .
```

**要求：** Python 3.10+

## 快速開始

```python
from financial_data_query import query

# 單一查詢 — 回傳 JSON
result = query("yahoo", "AAPL")
# {"aapl": [{"date": "2024-01-02", "open": 185.0, "high": 187.0, ...}, ...]}

# 批量查詢 — 共用瀏覽器 (Stooq)
result = query("stooq", ["AAPL", "TSLA", "MSFT"])
# {"aapl": [...], "tsla": [...], "msft": [...]}

# 保留 DataFrame 格式
df = query("yahoo", "AAPL", output="dataframe")
# pd.DataFrame with DatetimeIndex
```

## API

### `query(source, symbol, start=None, end=None, sub_field=None, frequency=None, output="json")`

| 參數 | 類型 | 說明 |
|------|------|------|
| `source` | `str` | 資料來源名稱：`"yahoo"`, `"fred"`, `"stooq"`, `"akshare"`, `"finra_margin"`, `"ici"`, `"tw_eco"`, `"tw_pmi"`, `"macroMicro"`, `"usTreasuryApi"`, `"multpl"`, `"dqydj"`, `"moea"`, `"zillow"`, `"optioncharts"`, `"mql5"`, `"eulerpool"`, `"investing"`, `"investing_pmi"`, `"jpInterTransactions"`, `"cftc"`, `"macrotrends"`, `"gdpnow"` |
| `symbol` | `str \| list[str]` | 商品代碼，或代號清單進行批量查詢 |
| `start` | `str` | 開始日期 `YYYY-MM-DD`，可選 |
| `end` | `str` | 結束日期 `YYYY-MM-DD`，可選 |
| `sub_field` | `str` | 指定回傳欄位，可選 |
| `frequency` | `str` | 資料頻率，可選 |
| `output` | `str` | 輸出格式：`"json"`（預設）或 `"dataframe"` |

**回傳：**
- `output="json"` → `dict[str, list[dict]]`
- `output="dataframe"` → `pd.DataFrame`

### JSON 格式

```json
{
  "aapl": [
    {"date": "2024-01-02", "open": 185.0, "high": 187.0, "low": 184.0, "close": 186.0, "volume": 52000000},
    {"date": "2024-01-03", "open": 186.5, "high": 188.0, "low": 185.0, "close": 187.0, "volume": 48000000}
  ],
  "tsla": [
    {"date": "2024-01-02", "open": 240.0, "high": 245.0, "low": 238.0, "close": 243.0, "volume": 95000000}
  ]
}
```

### 其他公開函數

```python
from financial_data_query import list_sources, register_source

# 列出所有已註冊的資料來源
list_sources()
```

### 快取機制

依資料源取得方式分為兩層：

- **下載檔案型**（`gdpnow`、`moea`、`tw_eco`/`tw_pmi`、`finra_margin`、`ici`、`jpInterTransactions`、`zillow`、`multpl`、`dqydj`、`macrotrends`）：下載的資料檔以 **1 天磁碟快取**存放於 `/tmp/financial_data_query/`（以檔案修改日期判斷，當日有效、重開機自動清除），同日後續查詢不重新下載；解析結果另做程序內記憶體快取。
- **API / 瀏覽器即時型**（`yahoo`、`fred`、`stooq`、`akshare`、`cftc`、`eulerpool`、`investing`、`investing_pmi`、`mql5`、`optioncharts`、`usTreasuryApi`、`macroMicro`）：每次即時抓取，部分來源僅有程序內記憶體快取。

> 快取只影響是否重新下載原始檔，回傳內容仍依 `start`/`end` 即時截取。`stooq` 含當日即時行情，刻意不做磁碟快取。

## 支援的資料來源

### Yahoo Finance (`"yahoo"`)

- 底層：`yfinance`
- 免 API key
- `sub_field` 支援：`open`, `high`, `low`, `close`, `volume`, `adjclose`

```python
result = query("yahoo", "AAPL", frequency="daily")
```

### FRED (`"fred"`)

- 底層：FRED REST API
- 需要 API key（免費申請：https://fred.stlouisfed.org/docs/api/api_key.html）

```python
result = query("fred", "CPIAUCSL")
```

### AkShare (`"akshare"`)

- 底層：`akshare` Python library
- 免 API key，無需瀏覽器
- 資料範圍：1990s 至今（A股），2014 至今（BDI/PMI）

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `bdi` | BDI 波罗的海干散货指數 |
| A股代號（如 `"000001"`, `"600519"`） | A股歷史行情 |
| `wci` | Drewry 世界集装箱指數 WCI (2016-至今) |
| `china_manufacturing_pmi` | 財新中國製造業 PMI (2014-至今) |
| `china_services_pmi` | 財新中國服務業 PMI (2014-至今) |

```python
# 安裝額外依賴
pip install akshare

# 查詢 BDI 指數週線
result = query("akshare", "bdi", frequency="weekly")

# 查詢 A股收盤價
result = query("akshare", "600519", sub_field="close")

# 查詢 Drewry WCI 世界集装箱指數
result = query("akshare", "wci")

# 查詢財新中國製造業 PMI（2014-至今）
result = query("akshare", "china_manufacturing_pmi")

# 查詢財新中國服務業 PMI（2014-至今）
result = query("akshare", "china_services_pmi")

# 批次查詢中國 PMI
query("akshare", ["china_manufacturing_pmi", "china_services_pmi"])

# 指定日期範圍
result = query("akshare", "000001", start="2024-01-01", end="2024-06-30")

# 批量查詢
result = query("akshare", ["000001", "600519"])
```

### Stooq (`"stooq"`)

- 底層：`undetected_chromedriver` + Selenium 網頁爬蟲
- 免 API key，需要 Chrome 瀏覽器
- 支援 CAPTCHA 自動識別（本地 LLM）
- 批量查詢共用單一瀏覽器，節省開關時間

```python
# 安裝額外依賴
pip install -e ".[stooq]"

# 批量查詢 — 共用一個瀏覽器
result = query("stooq", ["dx.c", "sp500.c"], start="2024-01-01", end="2024-12-31", frequency="1d")
```

**頻率參數：** `1d`（日）, `1wk`（周）, `1mo`（月）, `3mo`（季）, `1y`（年）

### FINRA Margin Statistics (`"finra_margin"`)

- 底層：直接下載 FINRA 發布的 Excel 檔案
- 免 API key
- 資料來源：https://www.finra.org/margin-statistics
- 資料範圍：1997-01 至今，每月更新

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `debit_balances` | 客戶信貸 (Debit Balances in Customers' Securities Margin Accounts) |
| `free_credit_cash` | 現金賬戶 (Free Credit Balances in Customers' Cash Accounts) |
| `free_credit_margin` | 融資賬戶 (Free Credit Balances in Customers' Securities Margin Accounts) |

```python
# 安裝額外依賴
pip install -e ".[finra_margin]"

# 查詢客戶信貸
result = query("finra_margin", "debit_balances")

# 指定日期範圍
result = query("finra_margin", "free_credit_cash", start="2024-01", end="2024-06")

# 批量查詢多個指標
result = query("finra_margin", ["debit_balances", "free_credit_margin"])
```

### ICI Fund Flows (`"ici"`)

- 底層：直接下載 ICI 發布的 XLS 檔案
- 免 API key
- 資料來源：Investment Company Institute
- 資料範圍：2024-01 至今，每週更新（MF/ETF/Combined）；2013-01 至今，每月更新（MMF）

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `mf_total` | 共同基金總淨現金流 |
| `mf_equity_total` | 股票型基金合計 |
| `mf_equity_domestic_total` | 國內股票型基金合計 |
| `mf_equity_domestic_large` | 國內大型股 |
| `mf_equity_domestic_mid` | 國內中型股 |
| `mf_equity_domestic_small` | 國內小型股 |
| `mf_equity_domestic_multi` | 國內多類股 |
| `mf_equity_domestic_other` | 國內其他 |
| `mf_equity_world_total` | 全球股票型基金合計 |
| `mf_equity_world_developed` | 已開發市場 |
| `mf_equity_world_emerging` | 新興市場 |
| `mf_hybrid` | 混合型基金 |
| `mf_bond_total` | 債券型基金合計 |
| `mf_bond_taxable_total` | 課稅債券合計 |
| `mf_bond_taxable_investment` | 投資等級 |
| `mf_bond_taxable_highyield` | 高收益 |
| `mf_bond_taxable_government` | 政府債券 |
| `mf_bond_taxable_multisector` | 多部門 |
| `mf_bond_taxable_global` | 全球債券 |
| `mf_bond_municipal` | 地方政府債券 |
| `etf_total` | ETF 總淨發行量 |
| `etf_equity_total` | 股票型 ETF 合計 |
| `etf_equity_domestic` | 國內股票型 ETF |
| `etf_equity_world` | 全球股票型 ETF |
| `etf_hybrid` | 混合型 ETF |
| `etf_bond_total` | 債券型 ETF 合計 |
| `etf_bond_taxable` | 課稅債券型 ETF |
| `etf_bond_municipal` | 地方政府債券型 ETF |
| `etf_commodity` | 商品型 ETF |
| `combined_total` | 總長期基金+ETF 資金流量 |
| `combined_equity_total` | 股票型基金+ETF 合計 |
| `combined_equity_domestic` | 國內股票型基金+ETF |
| `combined_equity_world` | 全球股票型基金+ETF |
| `combined_hybrid` | 混合型基金+ETF |
| `combined_bond_total` | 債券型基金+ETF 合計 |
| `combined_bond_taxable` | 課稅債券型基金+ETF |
| `combined_bond_municipal` | 地方政府債券型基金+ETF |
| `combined_commodity` | 商品型基金+ETF |
| `mmf_gov_total` | 貨幣市場基金-政府基金 總投資組合 |
| `mmf_gov_treasury` | 貨幣市場基金-政府基金 美國公債 |
| `mmf_gov_agency` | 貨幣市場基金-政府基金 政府機構債務 |
| `mmf_gov_repo_total` | 貨幣市場基金-政府基金 回購協議合計 |
| `mmf_gov_repo_agency` | 貨幣市場基金-政府基金 政府機構回購 |
| `mmf_gov_repo_treasury` | 貨幣市場基金-政府基金 公債回購 |
| `mmf_gov_repo_other` | 貨幣市場基金-政府基金 其他回購 |
| `mmf_gov_cdp` | 貨幣市場基金-政府基金 存單 |
| `mmf_gov_ntd` | 貨幣市場基金-政府基金 不可議轉定期存款（2016-04 起） |
| `mmf_gov_cp_total` | 貨幣市場基金-政府基金 商業本票合計 |
| `mmf_gov_cp_assetbacked` | 貨幣市場基金-政府基金 資產支持本票 |
| `mmf_gov_cp_financial` | 貨幣市場基金-政府基金 金融公司本票 |
| `mmf_gov_cp_nonfinancial` | 貨幣市場基金-政府基金 非金融公司本票 |
| `mmf_gov_otherabs` | 貨幣市場基金-政府基金 其他資產支持證券（2016-04 起） |
| `mmf_gov_muni_total` | 貨幣市場基金-政府基金 市政債務合計 |
| `mmf_gov_muni_vrdn` | 貨幣市場基金-政府基金 浮動利率需求票據 |
| `mmf_gov_muni_other` | 貨幣市場基金-政府基金 其他市政證券 |
| `mmf_gov_tob` | 貨幣市場基金-政府基金 認購選擇權債券（2016-04 起） |
| `mmf_gov_other_instrument` | 貨幣市場基金-政府基金 其他工具 |
| `mmf_gov_icfa` | 貨幣市場基金-政府基金 保險公司資金協議 |
| `mmf_gov_inv_company` | 貨幣市場基金-政府基金 投資公司 |
| `mmf_gov_nonus_sov` | 貨幣市場基金-政府基金 非美國主權債務（2016-04 起） |
| `mmf_gov_other_note` | 貨幣市場基金-政府基金 其他票據（僅至 2016-03） |
| `mmf_gov_wam` | 貨幣市場基金-政府基金 加權平均到期日 |
| `mmf_gov_wal` | 貨幣市場基金-政府基金 加權平均存續期 |
| `mmf_prime_total` | 貨幣市場基金-優質基金 總投資組合 |
| `mmf_prime_treasury` | 貨幣市場基金-優質基金 美國公債 |
| `mmf_prime_agency` | 貨幣市場基金-優質基金 政府機構債務 |
| `mmf_prime_repo_total` | 貨幣市場基金-優質基金 回購協議合計 |
| `mmf_prime_repo_agency` | 貨幣市場基金-優質基金 政府機構回購 |
| `mmf_prime_repo_treasury` | 貨幣市場基金-優質基金 公債回購 |
| `mmf_prime_repo_other` | 貨幣市場基金-優質基金 其他回購 |
| `mmf_prime_cdp` | 貨幣市場基金-優質基金 存單 |
| `mmf_prime_ntd` | 貨幣市場基金-優質基金 不可議轉定期存款（2016-04 起） |
| `mmf_prime_cp_total` | 貨幣市場基金-優質基金 商業本票合計 |
| `mmf_prime_cp_assetbacked` | 貨幣市場基金-優質基金 資產支持本票 |
| `mmf_prime_cp_financial` | 貨幣市場基金-優質基金 金融公司本票 |
| `mmf_prime_cp_nonfinancial` | 貨幣市場基金-優質基金 非金融公司本票 |
| `mmf_prime_otherabs` | 貨幣市場基金-優質基金 其他資產支持證券（2016-04 起） |
| `mmf_prime_muni_total` | 貨幣市場基金-優質基金 市政債務合計 |
| `mmf_prime_muni_vrdn` | 貨幣市場基金-優質基金 浮動利率需求票據 |
| `mmf_prime_muni_other` | 貨幣市場基金-優質基金 其他市政證券 |
| `mmf_prime_tob` | 貨幣市場基金-優質基金 認購選擇權債券（2016-04 起） |
| `mmf_prime_other_instrument` | 貨幣市場基金-優質基金 其他工具 |
| `mmf_prime_icfa` | 貨幣市場基金-優質基金 保險公司資金協議 |
| `mmf_prime_inv_company` | 貨幣市場基金-優質基金 投資公司 |
| `mmf_prime_nonus_sov` | 貨幣市場基金-優質基金 非美國主權債務（2016-04 起） |
| `mmf_prime_other_note` | 貨幣市場基金-優質基金 其他票據（僅至 2016-03） |
| `mmf_prime_wam` | 貨幣市場基金-優質基金 加權平均到期日 |
| `mmf_prime_wal` | 貨幣市場基金-優質基金 加權平均存續期 |
| `mmf_taxexempt_total` | 貨幣市場基金-免稅基金 總投資組合 |
| `mmf_taxexempt_treasury` | 貨幣市場基金-免稅基金 美國公債 |
| `mmf_taxexempt_agency` | 貨幣市場基金-免稅基金 政府機構債務 |
| `mmf_taxexempt_repo_total` | 貨幣市場基金-免稅基金 回購協議合計 |
| `mmf_taxexempt_repo_agency` | 貨幣市場基金-免稅基金 政府機構回購 |
| `mmf_taxexempt_repo_treasury` | 貨幣市場基金-免稅基金 公債回購 |
| `mmf_taxexempt_repo_other` | 貨幣市場基金-免稅基金 其他回購 |
| `mmf_taxexempt_cdp` | 貨幣市場基金-免稅基金 存單 |
| `mmf_taxexempt_cp_total` | 貨幣市場基金-免稅基金 商業本票合計 |
| `mmf_taxexempt_cp_assetbacked` | 貨幣市場基金-免稅基金 資產支持本票 |
| `mmf_taxexempt_cp_financial` | 貨幣市場基金-免稅基金 金融公司本票 |
| `mmf_taxexempt_cp_nonfinancial` | 貨幣市場基金-免稅基金 非金融公司本票 |
| `mmf_taxexempt_muni_total` | 貨幣市場基金-免稅基金 市政債務合計 |
| `mmf_taxexempt_muni_vrdn` | 貨幣市場基金-免稅基金 浮動利率需求票據 |
| `mmf_taxexempt_muni_other` | 貨幣市場基金-免稅基金 其他市政證券 |
| `mmf_taxexempt_other_instrument` | 貨幣市場基金-免稅基金 其他工具 |
| `mmf_taxexempt_inv_company` | 貨幣市場基金-免稅基金 投資公司 |
| `mmf_taxexempt_tob` | 貨幣市場基金-免稅基金 認購選擇權債券（2016-04 起） |
| `mmf_taxexempt_other_note` | 貨幣市場基金-免稅基金 其他票據（僅至 2016-03） |
| `mmf_taxexempt_wam` | 貨幣市場基金-免稅基金 加權平均到期日 |
| `mmf_taxexempt_wal` | 貨幣市場基金-免稅基金 加權平均存續期 |

```python
# 安裝額外依賴
pip install -e ".[ici]"

# 查詢共同基金總淨現金流
result = query("ici", "mf_total")

# 查詢 ETF 總淨發行量
result = query("ici", "etf_total")

# 指定日期範圍
result = query("ici", "mf_equity_total", start="2024-01-01", end="2024-06-30")

# 批量查詢
result = query("ici", ["mf_total", "etf_total", "combined_total"])

# 查詢貨幣市場基金 - 政府基金總投資組合
result = query("ici", "mmf_gov_total")

# 查詢貨幣市場基金 - 優質基金商業本票
result = query("ici", "mmf_prime_cp_total")

# 查詢貨幣市場基金 - 免稅基金市政債務
result = query("ici", "mmf_taxexempt_muni_total")

# 批量查詢貨幣市場基金三大類總投資組合
result = query("ici", ["mmf_gov_total", "mmf_prime_total", "mmf_taxexempt_total"])
```

### NCD 台灣經濟指標 (`"tw_eco"`)

- 底層：`undetected_chromedriver` 操作網頁後點擊「下載.xls」下載全量資料（每日快取於 `/tmp/financial_data_query/`，同日再查詢直接讀本地檔，不開瀏覽器）
- 免 API key，需要 Chrome 瀏覽器與 `python-calamine`
- 資料來源：國家發展委員會景氣偵測系統 (https://index.ndc.gov.tw/n/zh_tw/data/eco/index#/)
- 資料範圍：1982-01 至今，每月更新

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `領先指標綜合指數(點)` | 領先指標綜合指數 |
| `領先指標不含趨勢指數(點)` | 領先指標不含趨勢 |
| `外銷訂單動向指數(以家數計)` | 外銷訂單動向指數 |
| `貨幣總計數 M1B(百萬元)` | 貨幣總計數 M1B |
| `股價指數(Index 1966=100)` | 股價指數 |
| `工業及服務業受僱員工淨進入率(%)` | 工業及服務業淨進入率 |
| `建築物開工樓地板面積(千平方公尺)` | 建築物開工樓地板面積 |
| `半導體設備進口值(新台幣百萬元)` | 半導體設備進口值 |
| `同時指標綜合指數(點)` | 同時指標綜合指數 |
| `同時指標不含趨勢指數(點)` | 同時指標不含趨勢 |
| `工業生產指數(Index 2021=100)` | 工業生產指數 |
| `電力(企業)總用電量(十億度)` | 電力總用電量 |
| `製造業銷售量指數(Index 2021=100)` | 製造業銷售量指數 |
| `批發、零售及餐飲業營業額(十億元)` | 批發零售餐飲營業額 |
| `工業及服務業加班工時(小時)` | 加班工時 |
| `海關出口值(十億元)` | 海關出口值 |
| `機械及電機設備進口值(十億元)` | 機械電機設備進口值 |
| `落後指標綜合指數(點)` | 落後指標綜合指數 |
| `落後指標不含趨勢指數(點)` | 落後指標不含趨勢 |
| `失業率(%)` | 失業率 |
| `製造業單位產出勞動成本指數(Index 2021=100)` | 單位產出勞動成本指數 |
| `五大銀行新承做放款平均利率(百分點)` | 五大銀行放款平均利率 |
| `全體金融機構放款與投資(10億元)` | 金融機構放款與投資 |
| `製造業存貨價值(千元)` | 製造業存貨價值 |

```python
# 安裝額外依賴
pip install -e ".[tw_ndc]"

# 查詢領先指標綜合指數
result = query("tw_eco", "領先指標綜合指數(點)")

# 指定日期範圍
result = query("tw_eco", "領先指標綜合指數(點)", start="2020-01", end="2024-12")

# 批量查詢多個指標
result = query("tw_eco", ["領先指標綜合指數(點)", "失業率(%)"])
```

### NCD 台灣 PMI (`"tw_pmi"`)

- 底層：`undetected_chromedriver` 操作網頁後點擊「下載.xls」下載全量資料（每日快取於 `/tmp/financial_data_query/`，同日再查詢直接讀本地檔，不開瀏覽器）
- 免 API key，需要 Chrome 瀏覽器與 `python-calamine`
- 資料來源：國家發展委員會採購經理人指數 (https://index.ndc.gov.tw/n/zh_tw/data/PMI#/)
- 資料範圍：2012-07 至今，每月更新

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `製造業PMI` | 製造業 PMI 原始值 |
| `新增訂單數量` | 新增訂單數量指數 |
| `生產數量` | 生產數量指數 |
| `人力僱用數量` | 人力僱用數量指數 |
| `供應商交貨時間(%)` | 供應商交貨時間百分比 |
| `存貨(%)` | 存貨百分比 |
| `客戶存貨(%)` | 客戶存貨百分比 |
| `原物料價格(%)` | 原物料價格百分比 |
| `未完成訂單(%)` | 未完成訂單百分比 |
| `新增出口訂單(%)` | 新增出口訂單百分比 |
| `進口原物料數量(%)` | 進口原物料數量百分比 |
| `未來六個月展望(%)` | 未來六個月展望百分比 |
| `製造業PMI(季調值)(%)` | 製造業 PMI 季調值 |
| `新增訂單數量(季調值)(%)` | 新增訂單數量季調值 |
| `生產數量(季調值)(%)` | 生產數量季調值 |
| `人力僱用數量(季調值)(%)` | 人力僱用數量季調值 |

```python
# 安裝額外依賴
pip install -e ".[tw_ndc]"

# 查詢製造業 PMI
result = query("tw_pmi", "製造業PMI")

# 指定日期範圍
result = query("tw_pmi", "製造業PMI", start="2020-01", end="2024-12")

# 批量查詢
result = query("tw_pmi", ["製造業PMI", "新增訂單數量", "生產數量"])
```

### MacroMicro (`"macroMicro"`)

- 底層:`undetected_chromedriver` + Selenium 網頁爬蟲
- 免 API key，需要 Chrome 瀏覽器
- 資料來源：MacroMicro (https://www.macromicro.me)
- 使用前需先執行 `macroMicroSymbolLinkConnect()` 建立 symbol 映射

**建立 symbol 映射（只需輸入 URL，商品代號與描述自動提取）：**

```python
from financial_data_query.sources.macroMicro import macroMicroSymbolLinkConnect

macroMicroSymbolLinkConnect(
    "https://www.macromicro.me/series/23233/china-reverse-repo-rate-7-day"
)
```


```bash
python -c "from financial_data_query.sources.macroMicro import macroMicroSymbolLinkConnect; macroMicroSymbolLinkConnect('https://www.macromicro.me/series/23233/china-reverse-repo-rate-7-day')"
```

**Symbols：**

<!-- MACROMICRO_SYMBOLS_START -->
| Symbol | 說明 |
|--------|------|
| `china-dr007` | 404 Not Found |
| `china-reverse-repo-rate-7-day` | 中國-逆回購利率(日數據)-7天期 | 數據 |
| `ism-manufacturing-customersinventories` | US - ISM Purchasing Managers Index [PMI] - Customers' Inventories | Series |
| `ism-manufacturing-neworders` | US - ISM Purchasing Managers Index [PMI] - New Order | Series |
| `ism-pmi` | US - ISM Manufacturing Purchasing Managers Index [Manufacturing PMI] | Series |
| `us-new-tenant-rent-index` | US - New Tenant Rent Index | Series |
<!-- MACROMICRO_SYMBOLS_END -->

```python
# 安裝額外依賴
pip install -e ".[macroMicro]"

# 查詢
result = query("macroMicro", "china-reverse-repo-rate-7-day")

# 批量查詢
result = query("macroMicro", ["china-reverse-repo-rate-7-day", "cn-dr007"])
```

### 美國財政部公債拍賣 (`"usTreasuryApi"`)

- 底層：US Treasury Fiscal Data API
- 免 API key
- 資料來源：https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query
- 未來拍賣來源：https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/upcoming_auctions
- 資料範圍：1970 年至今，每週更新（拍賣日）

**商品代號：**

| 商品代號 | 債券期限 | 類型 |
|----------|----------|------|
| `bill_4w` | 4 週 | T-Bill（國庫券） |
| `bill_8w` | 8 週 | T-Bill（國庫券） |
| `bill_13w` | 13 週 | T-Bill（國庫券） |
| `bill_26w` | 26 週 | T-Bill（國庫券） |
| `bill_52w` | 52 週 | T-Bill（國庫券） |
| `note_2y` | 2 年 | T-Note（國庫券） |
| `note_3y` | 3 年 | T-Note（國庫券） |
| `note_5y` | 5 年 | T-Note（國庫券） |
| `note_7y` | 7 年 | T-Note（國庫券） |
| `note_10y` | 10 年 | T-Note（國庫券） |
| `bond_30y` | 30 年 | T-Bond（國庫券） |
| `allBond` | 所有期限 | 回傳日期範圍內的所有拍賣資料 |
| `debtMaturity` | 到期債務分析 | 配合 `start`（預設今天）和 `end`（**必填**）指定到期日期範圍 |
| `upcomingAuctions` | 未來拍賣 | 查詢未來即將發行與拍賣的美國公債，`start`（預設今天）/`end` 依拍賣日篩選 |

**到期分析回傳欄位：** `T_Bills`, `T_Notes`, `T_Bonds`, `TIPS`, `FRNs`（單位：美元，單行 DataFrame）

**未來拍賣回傳欄位（`upcomingAuctions`）：** 以 `auction_date`（拍賣日）為 index

| 欄位 | 說明 |
|------|------|
| `record_date` | 排程記錄日 |
| `security_type` | 券別（Bill / Note / Bond / TIPS Note / CMB） |
| `security_term` | 期限（例：2-Year, 4-Week） |
| `reopening` | 是否 reopening（Yes / No） |
| `cusip` | CUSIP 代號 |
| `offering_amt` | 發行金額（單位：百萬美元；未定時為空值） |
| `announcemt_date` | 公告日（API 原始拼字） |
| `issue_date` | 發行日 |

**回傳欄位：**

| 欄位 | 說明 |
|------|------|
| `issue_date` | 發行日 |
| `security_term` | 債券期限（例：10-Year, 13-Week） |
| `maturity_date` | 到期日 |
| `int_rate` | 票面利率（%） |
| `avg_med_yield` | 平均/中位收益率（%） |
| `high_yield` | 最高收益率（%） |
| `low_yield` | 最低收益率（%） |
| `offering_amount` | 發行金額（美元） |
| `total_accepted` | 總中标金額（美元） |
| `total_tendered` | 總投標金額（美元） |
| `bid_to_cover_ratio` | 投標覆蓋率（投標總額/中标總額） |
| `auction_format` | 拍賣方式（Multi-Price / Price-Based） |
| `primary_dealer_tendered` | 一級交易商投標金額 |
| `primary_dealer_accepted` | 一級交易商中标金額 |
| `comp_accepted` | 競爭標中标金額 |
| `comp_tendered` | 競爭標投標金額 |
| `noncomp_accepted` | 非競爭標中标金額 |
| `direct_bidder_tendered` | 直接投標人投標金額 |
| `direct_bidder_accepted` | 直接投標人中标金額 |
| `indirect_bidder_tendered` | 間接投標人投標金額 |
| `indirect_bidder_accepted` | 間接投標人中标金額 |
| `soma_tendered` | SOMA 投標金額 |
| `soma_accepted` | SOMA 中标金額 |
| `fima_noncomp_tendered` | FIMA 非競爭標投標金額 |
| `fima_noncomp_accepted` | FIMA 非競爭標中标金額 |
| `treas_retail_tenders_accepted` | 國庫零售投標中标金額 |
| `comp_tenders_accepted` | 競爭標投標筆數 |
| `noncomp_tenders_accepted` | 非競爭標投標筆數 |
| `treas_retail_accepted` | 國庫零售投標筆數 |

```python
# 查詢 10 年期公債
result = query("usTreasuryApi", "note_10y")

# 指定日期範圍
result = query("usTreasuryApi", "note_10y", start="2024-01-01", end="2024-12-31")

# 查詢所有期限的拍賣資料
result = query("usTreasuryApi", "allBond", start="2024-01-01", end="2024-12-31")

# 查詢 24 個月內到期的債務
result = query("usTreasuryApi", "debtMaturity", end="2026-12-31")

# 查詢未來即將拍賣的美國公債（預設今天之後）
result = query("usTreasuryApi", "upcomingAuctions")

# 查詢指定日期範圍內的未來拍賣
result = query("usTreasuryApi", "upcomingAuctions", start="2026-08-20", end="2026-12-31")

# 批量查詢多個期限
result = query("usTreasuryApi", ["note_2y", "note_10y", "bond_30y"])
```

### Multpl (`"multpl"`)

- 底層：`requests` + `xlrd` 解析 Shiller `ie_data.xls`
- 免 API key
- 資料來源：Shiller (https://shillerdata.com)
- 資料範圍：1871 年至今，每月更新
- 注意：Shiller 數據無 Sales 欄位，本銷比（P/S）請改用 `"dqydj"`

**Symbols：**

| Symbol | 說明 | 頻率 |
|--------|------|------|
| `sp500_div_yield` | S&P 500 殖利率 (Dividend Yield) | 月 |
| `sp500_pe` | S&P 500 本益比 (PE Ratio) | 月 |
| `shiller_pe` | Shiller 本益比 (CAPE) | 月 |
| `sp500_earn_yield` | S&P 500 盈餘收益率 (Earnings Yield) | 月 |
| `sp500_price` | S&P 500 歷史價格 (Historical Prices) | 月 |
| `sp500_earn_growth` | S&P 500 盈餘成長率 (Earnings Growth) | 季 |

```python
# 查詢 S&P 500 本益比
result = query("multpl", "sp500_pe")

# 查詢 Shiller PE
result = query("multpl", "shiller_pe", start="2000-01-01")

# 指定日期範圍
result = query("multpl", "sp500_div_yield", start="2020-01-01", end="2024-12-31")

# 批量查詢
result = query("multpl", ["sp500_pe", "shiller_pe", "sp500_div_yield"])
```

### DQYDJ S&P 500 估值 (`"dqydj"`)

- 底層：`requests` + `pandas.read_html` 解析頁面 `<details>` 內的 HTML 資料表（頁面頂部圖表為前端繪製，不含資料）
- 免 API key
- 資料來源：DQYDJ (https://dqydj.com)
- 資料範圍：`sp500_ps` 自 1946-01；P/E 與各收益率自 1871-01；皆到最新月份，頁面持續更新
- 每個頁面以 **1 天磁碟快取**存放於 `/tmp/financial_data_query/dqydj_<slug>.html`，解析結果另做程序內快取

**Symbols：**

| Symbol | 說明 | 頻率 | 頁面 |
|--------|------|------|------|
| `sp500_ps` | S&P 500 本銷比 (Price/Sales) | 月 | `sp-500-ps-ratio` |
| `sp500_pe` | S&P 500 本益比 (Price/Earnings) | 月 | `sp-500-pe-ratio` |
| `sp500_div_yield` | S&P 500 殖利率 (%) | 月 | `sp-500-dividend-yield` |
| `sp500_earn_yield` | S&P 500 盈餘收益率 (%) | 月 | `sp-500-earnings-yield` |
| `sp500_ppe` | S&P 500 高峰盈餘本益比 (PPE) | 月 | `sp-500-price-to-peak-earnings` |
| `sp500_peak_earn_yield` | S&P 500 高峰盈餘收益率 (%) | 月 | `sp-500-peak-earnings-yield` |

**回傳欄位：** `value`（該 symbol 的比率）加上同一張表的輔助欄位 `index_average`（指數月均點位）與 `sales_per_share` / `earnings_per_share` / `dividend_per_share` / `peak_earnings_per_share`；PPE 頁面另有 CPI 調整欄位 `cpi_peak_earnings_per_share`、`cpi_ppe`、`cpi_peak_earnings_yield`。用 `sub_field` 可只取其中一欄。

```python
# 查詢 S&P 500 本銷比（Shiller 數據沒有這個指標）
result = query("dqydj", "sp500_ps")

# 指定日期範圍
result = query("dqydj", "sp500_pe", start="2000-01-01")

# 批量查詢（同一頁面只下載一次）
result = query("dqydj", ["sp500_ps", "sp500_pe", "sp500_div_yield"])

# 只取每股營收
result = query("dqydj", "sp500_ps", sub_field="sales_per_share")
```

**注意：**

- 日期一律為每月 1 日；數值是該月的**月均指數**與**滾動12月（TTM）**財務數據，非月末點值
- 已去除 `$`、`,`、`%`、`†`（dqydj 的估計值記號）；`—` 轉為略過該列
- 與 `multpl`（Shiller）交叉驗證：2026-08、2026-09 的 P/E 與殖利率兩源數值一致

### MOEA 台灣外銷訂單 (`"moea"`)

- 底層：`selenium` + `webdriver-manager` 操作網頁後點擊「下載報表」下載全量 .xls（每日快取於 `/tmp/financial_data_query/`，同日再查詢直接讀本地檔，不開瀏覽器）
- 免 API key，需要 Chrome 瀏覽器與 `python-calamine`
- 數值為經濟部原始數據（含小數）；網頁表格顯示的四捨五入整數僅供展示
- 資料來源：經濟部出口貿易統計 (https://service.moea.gov.tw/EE520/investigate/InvestigateBA.aspx)
- 資料範圍：1984-09 至今，每月更新

**商品代號：**

| 類別 | 商品代號 |
|------|----------|
| 化工類 | `化學品`, `塑膠、橡膠及其製品` |
| 紡織類 | `紡織品` |
| 金屬類 | `基本金屬及其製品` |
| 電子類 | `電子產品` |
| 機械類 | `機械`, `電機產品` |
| 資訊通信 | `資訊與通信產品` |
| 運具類 | `運輸工具及其設備` |
| 其他 | `光學器材`, `礦產品`, `其他` |

**地區：** `美國`, `日本`, `中國大陸及香港`, `東協`, `歐洲`, `其他地區`

```python
# 安裝額外依賴
pip install webdriver-manager selenium

# 查詢單一商品所有地區（回傳每個地區的數值）
result = query("moea", "資訊與通信產品")
# {"資訊與通信產品": [{"date": "1984-09-30", "美國": 43.0, "日本": 9.0, ...}, ...]}

# 指定日期範圍
result = query("moea", "化學品", start="2024-01-01", end="2024-12-31")

# 批量查詢多個商品（共用單一瀏覽器 session）
result = query("moea", ["化學品", "電子產品", "機械"])
```

**回傳格式：** `date` (月終), 各地區欄位 (`美國`, `日本`, `中國大陸及香港`, `東協`, `歐洲`, `其他地區`)

**注意事項：**
- Symbol 只需商品代號，會自動包含所有 6 個地區
- 每次查詢抓取全量資料後在客戶端篩選
- **建議使用批量查詢以節省瀏覽器開關時間**

### Zillow (`"zillow"`)

- 底層：`requests` 下載 Zillow Research CSV
- 免 API key
- 資料來源：Zillow Research (https://www.zillow.com/research/)
- 資料地區：全美 (US)、紐約 (NY)、洛杉磯 (LA)
- 資料頻率：月

**Symbols：**

| Symbol | 說明 | 地區 |
|--------|------|------|
| `ZHVI` | Zillow 房價指數 (Home Value Index) | US, NY, LA |
| `ZHVF` | Zillow 房價預測 (Home Value Forecast) | US, NY, LA |
| `ZORI` | Zillow 租金指數 (Rental Index) | US, NY, LA |
| `ZORF` | Zillow 租金預測 (Rental Forecast) | US 僅全國 |
| `FSIT` | 待售房屋存貨量 (For-Sale Inventory) | US, NY, LA |
| `SALCNT` | 房屋銷售量 (Sales Count) | US, NY, LA |
| `MRKT` | 市場溫度指數 (Market Temperature Index) | US, NY, LA |
| `NCSC` | 新建房屋銷售量 (New Construction Sales) | US, NY, LA |
| `NHIN` | 購屋所需年收入 (New Homeowner Income Needed) | US, NY, LA |

```python
# 查詢全美租金指數
result = query("zillow", "ZORI")

# 查詢紐約房價指數
result = query("zillow", "ZHVI", sub_field="NY")

# 查詢洛杉磯市場溫度指數
result = query("zillow", "MRKT", sub_field="LA")

# 指定日期範圍
result = query("zillow", "ZHVI", sub_field="NY", start="2020-01-01", end="2024-12-31")

# 批量查詢
result = query("zillow", ["ZHVI", "ZORI", "FSIT"], sub_field="NY")
```

**注意事項：**
- `sub_field` 預設回傳全部三個地區，指定 `US`、`NY`、`LA` 可篩選單一地區
- `ZORF` 僅有全國數據，無地區數據

### OptionCharts (`"optioncharts"`)

- 底層：`requests` + `BeautifulSoup` 網頁爬蟲
- 免 API key
- 資料來源：OptionCharts (https://optioncharts.io)
- 資料範圍：2024-06 至今，每日更新

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `$SPX` | S&P 500 Index |
| `$NDX` | NASDAQ 100 |

**回傳欄位：**

| 欄位 | 說明 |
|------|------|
| `Close Price` | 收盤價 |
| `Option Volume Total` | 選擇權總成交量 |
| `Option Volume Put-Call Ratio` | 選擇權成交量 P/C 比 |
| `OI Total` | 選擇權總未平倉量 |
| `OI Put-Call Ratio` | 選擇權未平倉 P/C 比 |

```python
# 查詢 S&P 500 選擇權數據
result = query("optioncharts", "$SPX")

# 指定日期範圍
result = query("optioncharts", "$SPX", start="2024-07-01", end="2024-12-31")

# 指定欄位
result = query("optioncharts", "$SPX", sub_field="OI Put-Call Ratio")

# 降頻為週線/月線/季線
result = query("optioncharts", "$SPX", frequency="weekly")

# 批量查詢
result = query("optioncharts", ["$SPX", "$NDX"])
```

**注意事項：**
- 原始數據為日頻，`frequency` 可設 `weekly`、`monthly`、`quarterly` 進行重採樣
- Volume 欄位按頻率累加（sum），其他欄位取最後交易日值（last）

### MQL5 經濟日曆 (`"mql5"`)

- 底層：`requests` 直接下載 MQL5 經濟日曆 TSV 數據
- 免 API key，無需瀏覽器
- 資料來源：MQL5 Economic Calendar (https://www.mql5.com/en/economic-calendar)
- 資料範圍：約 10 年歷史，每月更新
- 批量查詢內建 2 秒延遲，避免被限流

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `eu_markit_composite_pmi` | 歐元區 Markit 綜合 PMI |
| `china_caixin_composite_pmi` | 中國財新綜合 PMI |
| `japan_markit_composite_pmi` | 日本 Markit 綜合 PMI |
| `brazil_markit_composite_pmi` | 巴西 Markit 綜合 PMI |
| `aus_cba_composite_pmi` | 澳洲 CBA 綜合 PMI |
| `us_markit_composite_pmi` | 美國 Markit 綜合 PMI |

**回傳欄位：**

| 欄位 | 說明 |
|------|------|
| `actual` | 今值（實際公布值） |
| `forecast` | 預測值 |
| `previous` | 前值 |

```python
# 查詢歐元區綜合 PMI
result = query("mql5", "eu_markit_composite_pmi")

# 指定日期範圍
result = query("mql5", "eu_markit_composite_pmi", start="2024-01-01", end="2024-12-31")

# 批量查詢多個國家
result = query("mql5", ["eu_markit_composite_pmi", "china_caixin_composite_pmi", "japan_markit_composite_pmi"])
```

**注意事項：**
- 部分日期的 `actual`、`forecast`、`previous` 可能為 `NaN`（尚未公布或無數據）
- 批量查詢時自動加入 2 秒延遲，避免被 MQL5 限流
- 回傳 JSON 時 `NaN` 值顯示為 `null`

### Eulerpool (`"eulerpool"`)

- 底層：`curl_cffi`（Chrome TLS 指紋，繞過 Cloudflare bot challenge）+ `cryptography`（AES-256-GCM 解密）
- 免 API key
- 資料來源：Eulerpool (https://eulerpool.com)
- 資料範圍：2012 年至今，每月更新
- 技術特點：以瀏覽器指紋發送請求（一般 `requests` 會被 Cloudflare 回 403），被限流時自動輪換 IPv6 位址（nmcli 斷線/重連，最多 3 次），batch 查詢間隔 8~15 秒隨機延遲

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `ism_mfg_deliveries` | ISM 製造業 - 供應商交貨 |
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

```python
# 安裝額外依賴
pip install -e ".[eulerpool]"

# 查詢 ISM 製造業供應商交貨
result = query("eulerpool", "ism_mfg_deliveries")

# 指定日期範圍
result = query("eulerpool", "ism_mfg_deliveries", start="2024-01-01", end="2024-12-31")

# 批量查詢多個指標
result = query("eulerpool", ["ism_mfg_deliveries", "ism_mfg_new_orders", "ism_mfg_employment"])
```

**注意事項：**
- 數值 >50 表示擴張（交貨加快），<50 表示收縮
- eulerpool.com 位於 Cloudflare 之後：非瀏覽器 TLS 指紋（`requests`/`urllib3`）會被回 HTTP 403 + `Just a moment...`，必須用 `curl_cffi` 的 `impersonate="chrome"`
- 被限流時自動輪換 IPv6 位址（最多 3 次）；Cloudflare 的 bot challenge 與 IP 無關，輪換位址無法解決
- 批量查詢時各 symbol 間自動加入 8~15 秒隨機延遲

### Investing.com CDS (`"investing"`)

- 底層：`cloudscraper` 繞過 Cloudflare
- 免 API key
- 資料來源：https://www.investing.com/rates-bonds/world-cds
- 以 `period=MAX` 回傳全部歷史資料，不受 160 筆限制（實測 US CDS 日線自 2008 年起共 4000+ 筆）

**Symbols：**

| 類別 | 代號 | 說明 |
|------|------|------|
| 主權 CDS | `us_cds_5y` | 美國 5 年期 CDS |
| 主權 CDS | `uk_cds_5y` | 英國 5 年期 CDS |
| 主權 CDS | `germany_cds_5y` | 德國 5 年期 CDS |
| 主權 CDS | `france_cds_5y` | 法國 5 年期 CDS |
| 主權 CDS | `italy_cds_5y` | 義大利 5 年期 CDS |
| 主權 CDS | `spain_cds_5y` | 西班牙 5 年期 CDS |
| 主權 CDS | `japan_cds_5y` | 日本 5 年期 CDS |
| 主權 CDS | `australia_cds_5y` | 澳洲 5 年期 CDS |
| 主權 CDS | `canada_cds_5y` | 加拿大 5 年期 CDS |
| 主權 CDS | `switzerland_cds_5y` | 瑞士 5 年期 CDS |
| 主權 CDS | `china_cds_5y` | 中國 5 年期 CDS |
| 主權 CDS | `india_cds_5y` | 印度 5 年期 CDS |
| 主權 CDS | `south_korea_cds_5y` | 南韓 5 年期 CDS |
| 主權 CDS | `brazil_cds_5y` | 巴西 5 年期 CDS |
| 主權 CDS | `mexico_cds_5y` | 墨西哥 5 年期 CDS |
| 主權 CDS | `saudi_arabia_cds_5y` | 沙烏地阿拉伯 5 年期 CDS |
| 主權 CDS | `turkey_cds_5y` | 土耳其 5 年期 CDS |
| 主權 CDS | `south_africa_cds_5y` | 南非 5 年期 CDS |
| 主權 CDS | `indonesia_cds_5y` | 印尼 5 年期 CDS |
| 主權 CDS | `egypt_cds_5y` | 埃及 5 年期 CDS |
| 主權 CDS | `israel_cds_5y` | 以色列 5 年期 CDS |
| 金融 CDS | `bofa_cds_5y` | 美國銀行 5 年期 CDS |
| 金融 CDS | `goldman_sachs_cds_5y` | 高盛 5 年期 CDS |
| 金融 CDS | `morgan_stanley_cds_5y` | 摩根士丹利 5 年期 CDS |
| 金融 CDS | `citigroup_cds_5y` | 花旗集團 5 年期 CDS |

```python
# 安裝額外依賴
pip install -e ".[investing]"

# 預設日資料
result = query("investing", "us_cds_5y")

# 指定月頻率
result = query("investing", "us_cds_5y", frequency="monthly")

# 指定欄位（開盤價）
result = query("investing", "us_cds_5y", sub_field="open")

# 指定日期範圍
result = query("investing", "us_cds_5y", start="2026-01-01", end="2026-06-30")

# 批量查詢
result = query("investing", ["us_cds_5y", "italy_cds_5y", "bofa_cds_5y"])
```

**注意事項：**
- 預設頻率 `daily`，搭配 `period=MAX` 回傳全部歷史（US CDS 自 2008 年起）
- 底層 API 仍需 `pointscount=160`，但 `period=MAX` 會使 API 無視該限制回傳全部資料
- `sub_field` 支援 `open`、`high`、`low`、`close`（預設 `close`）

### Investing.com PMI (`"investing_pmi"`)

- 底層：Camofox 瀏覽器（SVG 圖表 tooltip 提取）
- 免 API key，需要 Camofox 瀏覽器服務（`http://127.0.0.1:9377`）
- 資料來源：https://hk.investing.com/economic-calendar
- 資料範圍：1970 年至今，每月更新
- **無資料點上限**（遠超 CDS 的 160 筆限制）

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `us_ism_manufacturing_pmi` | ISM 製造業 PMI |
| `us_ism_services_pmi` | ISM 服務業 PMI |
| `us_markit_manufacturing_pmi` | 美國 Markit 製造業 PMI |
| `us_markit_services_pmi` | 美國 Markit 服務業 PMI |
| `us_markit_composite_pmi` | 美國 Markit 綜合 PMI |
| `us_chicago_pmi` | 芝加哥 PMI |
| `us_ism_manufacturing_prices` | ISM 製造業價格指數 |
| `china_manufacturing_pmi` | 中國製造業 PMI |
| `china_non_manufacturing_pmi` | 中國非製造業 PMI |
| `china_composite_pmi` | 中國綜合 PMI |
| `china_caixin_manufacturing_pmi` | 財新中國製造業 PMI |
| `china_caixin_services_pmi` | 財新中國服務業 PMI |
| `germany_markit_services_pmi` | 德國服務業 PMI |
| `uk_markit_manufacturing_pmi` | 英國製造業 PMI |
| `saudi_arabia_markit_composite_pmi` | 沙烏地阿拉伯綜合 PMI |

```python
# 查詢 ISM 製造業 PMI
result = query("investing_pmi", "us_ism_manufacturing_pmi")

# 指定日期範圍
result = query("investing_pmi", "us_ism_manufacturing_pmi", start="2020-01-01", end="2024-12-31")

# 批量查詢多個國家/指標
result = query("investing_pmi", [
    "us_ism_manufacturing_pmi", "china_manufacturing_pmi",
    "eu_markit_composite_pmi", "japan_markit_composite_pmi"
])
```

**注意事項：**
- 從 SVG chart tooltip 提取數據，無需解析路徑或校準座標
- 僅支援已確認 event ID 的 symbol（`_SYMBOL_MAP` 中非 `None` 者）
- 未確認的 symbol 需先呼叫 `update_event_id()` 設定 slug 與 event ID
- 因瀏覽器渲染限制，首次查詢約需 5-8 秒

### 日本 MOF 國際證券交易 (`"jpInterTransactions"`)

- 底層：`requests` 直接下載 MOF CSV
- 免 API key，無需瀏覽器
- 資料來源：日本財務省 (https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/)
- 資料範圍：2005-01 至今，每週更新
- 單位：億日元 (100 million Yen)

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `all` | 全部資料（單一 CSV，無其他 symbol） |

**回傳欄位（18 個）：**

| 欄位 | 說明 |
|------|------|
| `outward_equity_acq` / `dis` / `net` | 對外證券投資 - 股票 |
| `outward_lt_debt_acq` / `dis` / `net` | 對外證券投資 - 長期債券 |
| `outward_st_debt_acq` / `dis` / `net` | 對外證券投資 - 短期債券 |
| `inward_equity_acq` / `dis` / `net` | 對內證券投資 - 股票 |
| `inward_lt_debt_acq` / `dis` / `net` | 對內證券投資 - 長期債券 |
| `inward_st_debt_acq` / `dis` / `net` | 對內證券投資 - 短期債券 |

- `acq` = 取得 (acquired)、`dis` = 處分 (disposed)、`net` = 淨額 (acquired - disposed)
- 正值表示淨買入，負值表示淨賣出

```python
# 查詢全部資料
result = query("jpInterTransactions", "all")

# 指定日期範圍
result = query("jpInterTransactions", "all", start="2025-01-01", end="2025-12-31")

# 指定欄位：日本投資者對外淨買入股票
result = query("jpInterTransactions", "all", sub_field="outward_equity_net")
```

### Macrotrends.net 信用利差 (`"macrotrends"`)

- 底層：undetected-chromedriver 通過 Cloudflare + 頁內同步 XHR 取 JSON API
- 免 API key，需要 Chrome 瀏覽器
- 資料來源：https://www.macrotrends.net/
- 資料範圍：1996 至今，日頻更新
- 單位：%（OAS 信用利差）
- 每日本地快取（JSON 檔案），同日後續查詢不開瀏覽器

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `bb_high_yield_oas` | ICE BofA BB & Lower 高收益債 OAS |
| `ccc_high_yield_oas` | ICE BofA CCC & Lower 高收益債 OAS |

```python
# 安裝額外依賴
pip install financial-data-query[macrotrends]

# 查詢 BB 級高收益債信用利差
result = query("macrotrends", "bb_high_yield_oas")

# 指定日期範圍
result = query("macrotrends", "bb_high_yield_oas", start="2020-01-01", end="2024-12-31")

# 批量查詢（共用瀏覽器 session）
result = query("macrotrends", ["bb_high_yield_oas", "ccc_high_yield_oas"])
```

⚠️ Macrotrends.net 有 Cloudflare 保護，headless Chrome 會被擋；無顯示器環境需用 `xvfb-run` 執行。

### Atlanta Fed GDPNow (`"gdpnow"`)

- 底層：下載 `GDPTrackingModelDataAndForecasts.xlsx`，組合 `TrackingArchives`（已完成季度）+ `TrackingHistory`（目前季度）
- 免 API key
- 資料來源：https://www.atlantafed.org/cqer/research/gdpnow
- 資料範圍：2014Q2 至今，每月 6–7 次更新
- 1 天磁碟快取（`/tmp/financial_data_query/gdpnow.xlsx`）

> 每一列 = 一個「預測日期」對某「目標季度」的 nowcast。index `date` 為**預測發布日期**，另含 `quarter` 欄位（`YYYYQn`）。`start`/`end` 篩選預測日期。

**主要 Symbols：** `gdp_nowcast`（headline，%）、`pce`/`gpdi`/`equipment`/`residential`/`government`/`exports`… 等 GDP 成分（%）、`net_exports_current`/`change_inventory_investment`… 等存量（$Bil）、`bea_advance_estimate`/`forecast_error`（僅已完成季度）。完整清單見 `skills/refs/gdpnow.md`。

```python
# 安裝額外依賴
pip install financial-data-query[gdpnow]

# 目前季度的 GDP Nowcast 演化
result = query("gdpnow", "gdp_nowcast", start="2026-09-01")

# DataFrame 含 quarter 欄位，可篩選目標季度
df = query("gdpnow", "gdp_nowcast", output="dataframe")
q4 = df[df["quarter"] == "2026Q4"]
```

⚠️ 淨出口/存貨**存量**欄位基準年不同（已完成季度 2009 年美元、目前季度 2017 年美元），跨季度不可直接比較；年增率成分與 GDP Nowcast 一致可比。

### CNN 恐慌贪婪指数 (`"fearGreedIndex"`)

- 底層：CNN 官方 dataviz JSON API（`production.dataviz.cnn.io/index/fearandgreed/graphdata`），無需解析 HTML
- 免 API key（僅需 `requests`，已為核心依賴）
- 資料來源：https://www.cnn.com/markets/fear-and-greed
- 資料範圍：歷史序列**最長約 5 年**（透過 date 參數端點 `graphdata/YYYY-MM-DD` 回溯；未指定 `start` 預設取最大可用窗口）。CNN 僅保留約 6 年 rolling window，早於 ~5 年的 `start` 會被鉗制到下限
- 程序內快取（依解析後的日期窗口分鍵快取，同一次執行不重複抓）

> 呼叫方式參考 https://github.com/rambda/fear-greed-index 對 CNN API 的调用（需瀏覽器般的 headers）。

**Symbols：**

| Symbol | 說明 |
|--------|------|
| `current` | 當前快照（單列）：總分/評級、各期前值、七成分當前分數與評級 |
| `fear_greed` | 恐慌贪婪总指数历史序列（`value` = 0–100 分數） |
| `market_volatility_vix` | 成分歷史：VIX 波動率（原始指標值，index_pts） |
| `market_momentum_sp500` | 成分歷史：S&P 500 對 125 日均線（原始點位） |
| `junk_bond_demand` | 成分歷史：垃圾債利差（原始利差，pct） |
| `stock_price_strength` / `stock_price_breadth` / `put_call_options` / `safe_haven_demand` | 其餘成分原始指標 |
| `market_volatility_vix_50` / `market_momentum_sp125` | CNN 另附的替代序列 |

**回傳欄位：**
- 歷史序列：`date`、`value`（依 symbol 附加 `value_score_0_100` / `value_index_pts` / `value_pct` / `value_ratio`）、`rating`（fear/greed 評級）
- `current`：`score_0_100`、`rating`、`previous_{close,1_week,1_month,1_year}_0_100`、`<成分>_score_0_100`、`<成分>_rating`

```python
# 當前總分與各成分拆解
result = query("fearGreedIndex", "current")

# 總指數歷史（0-100 分數）
result = query("fearGreedIndex", "fear_greed", start="2026-01-01")

# 成分原始指標（如 VIX）+ 評級
result = query("fearGreedIndex", "market_volatility_vix", start="2026-11-01")
```

⚠️ 成分 symbol 的 `value` 是該成分的**原始指標值**（VIX 點位、S&P 500 點位、利差…），**非** 0–100 子分數；各成分的 0–100 子分數只在 `current` 快照以 `<成分>_score_0_100` 提供。`rating` 欄位為該時點的 fear/greed 定性評級。

⚠️ 歷史最長約 5 年（CNN rolling window 限制）；需要 2011 年起的完整歷史請用社群存檔（如 whit3rabbit/fear-greed-data）。

## 設定

### FRED API Key

專案根目錄建立 `.env` 檔案：

```bash
FRED_API_KEY=your_api_key_here
```

`.env` 已加入 `.gitignore`，不會被提交到版本控制。也可以透過環境變數設定：

```bash
export FRED_API_KEY=your_api_key_here
```

### Stooq CAPTCHA 識別

Stooq 需要本地 LLM 識別 CAPTCHA。預設使用 `http://localhost:12345/v1`（llama.cpp API），model `qwen3.5-9b`。

## 擴充自訂資料來源

繼承 `DataSourceFetcher` 並註冊：

```python
from financial_data_query import register_source
from financial_data_query.base import DataSourceFetcher
import pandas as pd

class MyFetcher(DataSourceFetcher):
    source_name = "my_source"

    def fetch(self, symbol, start=None, end=None, sub_field=None, frequency=None) -> pd.DataFrame:
        # 實作你的資料查詢邏輯
        return pd.DataFrame(...)

    # 可選：覆寫 batch_fetch 以優化批量查詢
    def batch_fetch(self, symbols, start=None, end=None, sub_field=None, frequency=None):
        # 預設逐個呼叫 fetch()，可覆寫以共用資源
        return super().batch_fetch(symbols, start=start, end=end, sub_field=sub_field, frequency=frequency)

register_source(MyFetcher)

# 現在可以使用
result = query("my_source", "SYMBOL")
```

## 錯誤處理

| 例外類別 | 觸發條件 |
|----------|----------|
| `DataSourceError` | 所有資料來源相關錯誤的基底類 |
| `DataSourceNotFoundError` | 未知的資料來源名稱 |
| `ConfigError` | API key 或設定缺失 |
| `FetchError` | 網路請求失敗或 API 回傳錯誤 |

```python
from financial_data_query import query
from financial_data_query.errors import DataSourceError

try:
    result = query("yahoo", "INVALID_SYMBOL")
except DataSourceError as e:
    print(f"查詢失敗: {e}")
```

## 開發

```bash
# 安裝開發依賴
pip install -e ".[dev]"

# 執行測試
pytest tests/ -v
```
