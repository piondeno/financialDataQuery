# 金融商品代號查詢表

---

## 資料源：`fred`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 利率 | `DGS10` | 10 年公債殖利率 |
| 利率 | `DGS2` | 2 年公債殖利率 |
| 利率 | `SOFR` | 擔保隔夜融資利率 |
| 利率 | `IORB` | 儲備金餘額利率 |
| 利率 | `T10Y2Y` | 10-2 年利差 (殖利率曲線) |
| 貨幣 | `M2SL` | M2 貨幣供給（名目） |
| 貨幣 | `M2REAL` | 實質 M2 貨幣供給 |
| 通膨 | `CPIAUCSL` | 名目 CPI |
| 通膨 | `CPILFESL` | 核心 CPI（不含食物與能源） |
| 通膨 | `PCEPI` | 名目 PCE |
| 通膨 | `PCEPILFE` | 核心 PCE |
| 通膨 | `STICKCPIM159SFRBATL` | 黏性價格 CPI |
| 通膨 | `CORESTICKM159SFRBATL` | 核心黏性價格 CPI |
| 通膨 | `FLEXCPIM159SFRBATL` | 彈性價格 CPI |
| 通膨 | `COREFLEXCPIM159SFRBATL` | 核心彈性價格 CPI |
| GDP | `GDP` | 名目 GDP |
| 消費 | `PCEC96` | 實質個人消費支出 |
| 消費 | `PCEDGC96` | 實際 PCE：耐用品 |
| 消費 | `PCESC96` | 實際 PCE：服務 |
| 消費 | `DGDSRX1` | 實際 PCE：商品 |
| 消費 | `PCENDC96` | 實際 PCE：非耐久財 |
| 消費 | `DFXARX1M020SBEA` | 實際 PCE：食品 |
| 消費 | `DNRGRX1M020SBEA` | 實際 PCE：能源商品和服務 |
| 零售 | `RSXFS` | 零售銷售初值 |
| 零售 | `RETAILIRSA` | 零售業庫存銷售比 |
| 就業 | `UNRATE` | 失業率 |
| 就業 | `ICSA` | 初領失業金人數 |
| 就業 | `IURSA` | 保險失業率 |
| 就業 | `SAHMCURRENT` | 薩姆規則衰退指標 |
| 就業 | `MANEMP` | 製造業就業人數 |
| 工業 | `INDPRO` | 工業生產指數 |
| 工業 | `TCU` | 產能利用率 |
| 工業 | `AWHAEMAN` | 製造業每週平均工時 |
| 生產力 | `PRS85006091` | 非農勞動生產力每小時 |
| 生產力 | `PRS30006092` | 製造業勞動生產力每小時 |
| 生產力 | `PRS85006111` | 非農單位勞動成本每小時 |
| 生產力 | `PRS30006112` | 製造業單位勞動成本每小時 |
| 投資 | `B985RC1Q027SBEA` | 軟體投資 |
| 投資 | `Y006RC1Q027SBEA` | 研發投資 |
| 投資 | `Y001RC1Q027SBEA` | 智慧財產權投資 |
| 人口 | `POPTHM` | 美國總人口 |

---

## 資料源：`yahoo`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 商品 | `GC=F` | 黃金期貨價格 |
| 商品 | `CL=F` | 西德州原油期貨價格 |
| 商品 | `BZ=F` | 布蘭特原油期貨價格 |
| 商品 | `^DJCI` | 道瓊工業平均指數 |
| 商品 | `^SPGSCI` | S&P GSCI 期貨指數 |
| 匯率 | `DX-Y.NYB` | 美元指數 |
| 匯率 | `CNY=X` | 在岸人民幣兌美元 |
| 匯率 | `CNH=X` | 離岸人民幣兌美元 |
| 匯率 | `EURUSD=X` | 歐元兌美元 |
| 指數 | `^VIX` | VIX 恐慌指數 |
| 指數 | `^GSPC` | S&P 500 指數 |
| 商品 | `ZW=F` | 芝加哥SRW小麥期貨 |
| 商品 | `NG=F` | 天然氣期貨 |

---

## 資料源：`akshare`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 運費指數 | `bdi` | 波羅的海乾散貨指數 |
| 集運指數 | `wci` | Drewry 世界集装箱指數 (2016-至今) |
| A股 | `000001`, `600519` 等 | A股歷史行情（需輸入股票代碼） |
| PMI | `china_manufacturing_pmi` | 財新中國製造業 PMI (2014-至今) |
| PMI | `china_services_pmi` | 財新中國服務業 PMI (2014-至今) |
| 回購定盤利率 | `fr001` | 回購定盤利率 FR001（隔夜） |
| 回購定盤利率 | `fr007` | 回購定盤利率 FR007（7 天期） |
| 回購定盤利率 | `fr014` | 回購定盤利率 FR014（14 天期） |
| 銀銀間回購定盤利率 | `fdr001` | 銀銀間回購定盤利率 FDR001（隔夜） |
| 銀銀間回購定盤利率 | `fdr007` | 銀銀間回購定盤利率 FDR007（7 天期） |
| 銀銀間回購定盤利率 | `fdr014` | 銀銀間回購定盤利率 FDR014（14 天期） |

呼叫格式：`{"source":"akshare","symbols":["bdi"]}`

---

## 資料源：`stooq`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 美股 | `aapl.us` | Apple |
| 美股 | `tsla.us` | Tesla |
| 美股 | `msft.us` | Microsoft |
| 指數 | `^USLC` | U.S. Large Cap CFD |
| 指數 | `dx.c` | 美元指數 |
| 匯率 | `usdeurf.f` | 歐元兌美元 |
| 現貨 | `xauusd` | 黃金現貨 |
| 現貨 | `xagusd` | 白銀現貨 |
| 加密貨幣 | `btcusd.cc` | 比特幣 |

呼叫格式：`{"source":"stooq","symbols":["aapl.us"]}`

**注意事項：**
- 商品代號後綴：`.us`（美股）、`.c`（指數）、`.f`（匯率）、`.cf`（期貨）、`.cc`（加密貨幣）
- 需要 Chrome 瀏覽器安裝在系統中
- 支援 `frequency`：`"1d"`（日）、`"1wk"`（周）、`"1mo"`（月）、`"3mo"`（季）、`"1y"`（年）
- 支援 `sub_field`：`"Open"`、`"High"`、`"Low"`、`"Close"`、`"Volume"`
- 批量查詢會共用同一個瀏覽器實例
- CAPTCHA 識別需要本地 LLM（預設 `localhost:12345`，model `qwen3.5-9b`）
- 爬蟲速度較慢，每次查詢約需數秒

---

## 資料源：`usTreasuryApi`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 短期國庫票據 (Bill) | `bill_4w` | 4 週公債 |
| 短期國庫票據 (Bill) | `bill_8w` | 8 週公債 |
| 短期國庫票據 (Bill) | `bill_13w` | 13 週公債 |
| 短期國庫票據 (Bill) | `bill_26w` | 26 週公債 |
| 短期國庫票據 (Bill) | `bill_52w` | 52 週公債（1 年） |
| 中期國庫券 (Note) | `note_2y` | 2 年期公債 |
| 中期國庫券 (Note) | `note_3y` | 3 年期公債 |
| 中期國庫券 (Note) | `note_5y` | 5 年期公債 |
| 中期國庫券 (Note) | `note_7y` | 7 年期公債 |
| 中期國庫券 (Note) | `note_10y` | 10 年期公債 |
| 長期國庫債券 (Bond) | `bond_30y` | 30 年期公債 |
| 全部品種 | `allBond` | 所有期限公債 |
| 到期分析 | `debtMaturity` | 到期債務分析（配合 `start`/`end` 指定日期範圍，`start` 預設今天，`end` 必填） |
| 未來拍賣 | `upcomingAuctions` | 未來即將發行與拍賣的美國公債（`start` 預設今天，依拍賣日篩選） |

呼叫格式：`{"source":"usTreasuryApi","symbols":["note_10y"]}`

**到期分析回傳欄位：** `T_Bills`, `T_Notes`, `T_Bonds`, `TIPS`, `FRNs`（單位：美元，單行 DataFrame）

---

## 資料源：`macroMicro`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 房地產 | `us-new-tenant-rent-index` | 美國新租客租金指數 (季頻，2005-至今) |


---

## 資料源：`tw_pmi`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| PMI | `製造業PMI` | 製造業 PMI 原始值 |
| PMI | `製造業PMI(季調值)(%)` | 製造業 PMI 季調值 |
| 訂單 | `新增訂單數量` | 新增訂單數量指數 |
| 訂單 | `新增訂單數量(季調值)(%)` | 新增訂單數量季調值 |
| 訂單 | `新增出口訂單(%)` | 新增出口訂單百分比 |
| 生產 | `生產數量` | 生產數量指數 |
| 生產 | `生產數量(季調值)(%)` | 生產數量季調值 |
| 人力 | `人力僱用數量` | 人力僱用數量指數 |
| 人力 | `人力僱用數量(季調值)(%)` | 人力僱用數量季調值 |
| 交貨 | `供應商交貨時間(%)` | 供應商交貨時間 |
| 存貨 | `存貨(%)` | 存貨百分比 |
| 存貨 | `客戶存貨(%)` | 客戶存貨百分比 |
| 價格 | `原物料價格(%)` | 原物料價格指數 |
| 訂單 | `未完成訂單(%)` | 未完成訂單指數 |
| 進出口 | `進口原物料數量(%)` | 進口原物料數量指數 |
| 展望 | `未來六個月展望(%)` | 未來六個月展望指數 |

呼叫格式：`{"source":"tw_pmi","symbols":["製造業PMI"]}`

---

## 資料源：`tw_eco`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 領先 | `領先指標綜合指數(點)` | 領先指標綜合指數 |
| 領先 | `領先指標不含趨勢指數(點)` | 領先指標不含趨勢指數 |
| 領先 | `外銷訂單動向指數(以家數計)` | 外銷訂單動向指數 |
| 領先 | `貨幣總計數 M1B(百萬元)` | 貨幣總計數 M1B |
| 領先 | `股價指數(Index 1966=100)` | 股價指數 |
| 領先 | `工業及服務業受僱員工淨進入率(%)` | 工業及服務業淨進入率 |
| 領先 | `建築物開工樓地板面積(千平方公尺)` | 建築物開工樓地板面積 |
| 領先 | `半導體設備進口值(新台幣百萬元)` | 半導體設備進口值 |
| 同時 | `同時指標綜合指數(點)` | 同時指標綜合指數 |
| 同時 | `同時指標不含趨勢指數(點)` | 同時指標不含趨勢指數 |
| 同時 | `工業生產指數(Index 2021=100)` | 工業生產指數 |
| 同時 | `電力(企業)總用電量(十億度)` | 電力總用電量 |
| 同時 | `製造業銷售量指數(Index 2021=100)` | 製造業銷售量指數 |
| 同時 | `批發、零售及餐飲業營業額(十億元)` | 批發零售餐飲營業額 |
| 同時 | `工業及服務業加班工時(小時)` | 加班工時 |
| 同時 | `海關出口值(十億元)` | 海關出口值 |
| 同時 | `機械及電機設備進口值(十億元)` | 機械電機設備進口值 |
| 落後 | `落後指標綜合指數(點)` | 落後指標綜合指數 |
| 落後 | `落後指標不含趨勢指數(點)` | 落後指標不含趨勢指數 |
| 落後 | `失業率(%)` | 失業率 |
| 落後 | `製造業單位產出勞動成本指數(Index 2021=100)` | 單位產出勞動成本指數 |
| 落後 | `五大銀行新承做放款平均利率(百分點)` | 五大銀行放款平均利率 |
| 落後 | `全體金融機構放款與投資(10億元)` | 金融機構放款與投資 |
| 落後 | `製造業存貨價值(千元)` | 製造業存貨價值 |

呼叫格式：`{"source":"tw_eco","symbols":["領先指標綜合指數(點)"]}`

---

## 資料源：`finra_margin`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 融資餘額 | `debit_balances` | 客戶融資餘額 |
| 現金賬戶 | `free_credit_cash` | 現金賬戶餘額 |
| 融資賬戶 | `free_credit_margin` | 融資賬戶餘額 |

呼叫格式：`{"source":"finra_margin","symbols":["debit_balances"]}`

---

## 資料源：`ici`

美國投資公司協會 (ICI) 基金資金流量數據。MF/ETF/Combined 為每週數據（2024-01 至今），MMF 為每月數據（2013-01 至今）。

### 共同基金 (Mutual Fund)

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 總計 | `mf_total` | 長期共同基金總計 |
| 股票型 - 總計 | `mf_equity_total` | 股票型基金總計 |
| 股票型 - 國內 | `mf_equity_domestic_total` | 國內股票型總計 |
| 股票型 - 大盤股 | `mf_equity_domestic_large` | 大型股 |
| 股票型 - 中盤股 | `mf_equity_domestic_mid` | 中型股 |
| 股票型 - 小盤股 | `mf_equity_domestic_small` | 小型股 |
| 股票型 - 多檔股 | `mf_equity_domestic_multi` | 多檔股 |
| 股票型 - 其他 | `mf_equity_domestic_other` | 其他國內 |
| 股票型 - 全球 | `mf_equity_world_total` | 全球股票型總計 |
| 股票型 - 已開發市場 | `mf_equity_world_developed` | 已開發市場 |
| 股票型 - 新興市場 | `mf_equity_world_emerging` | 新興市場 |
| 混合型 | `mf_hybrid` | 混合型基金 |
| 債券型 - 總計 | `mf_bond_total` | 債券型基金總計 |
| 債券型 - 應稅 | `mf_bond_taxable_total` | 應稅債券型總計 |
| 債券型 - 投資等級 | `mf_bond_taxable_investment` | 投資等級 |
| 債券型 - 高收益債 | `mf_bond_taxable_highyield` | 垃圾債/高收益債 |
| 債券型 - 公債 | `mf_bond_taxable_government` | 公債 |
| 債券型 - 多部門 | `mf_bond_taxable_multisector` | 多部門債券 |
| 債券型 - 全球債 | `mf_bond_taxable_global` | 全球債券 |
| 債券型 - 市政債 | `mf_bond_municipal` | 市政工程債 |

### ETF

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 總計 | `etf_total` | ETF 總計 |
| 股票型 - 總計 | `etf_equity_total` | 股票型 ETF 總計 |
| 股票型 - 國內 | `etf_equity_domestic` | 國內股票型 |
| 股票型 - 全球 | `etf_equity_world` | 全球股票型 |
| 混合型 | `etf_hybrid` | 混合型基金 |
| 債券型 - 總計 | `etf_bond_total` | 債券型 ETF 總計 |
| 債券型 - 應稅 | `etf_bond_taxable` | 應稅債券型 |
| 債券型 - 市政債 | `etf_bond_municipal` | 市政工程債 |
| 大宗商品 | `etf_commodity` | 商品 ETF |

### 合併 (MF + ETF)

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 總計 | `combined_total` | 共同基金+ETF 總計 |
| 股票型 - 總計 | `combined_equity_total` | 股票型基金總計 |
| 股票型 - 國內 | `combined_equity_domestic` | 國內股票型 |
| 股票型 - 全球 | `combined_equity_world` | 全球股票型 |
| 混合型 | `combined_hybrid` | 混合型基金 |
| 債券型 - 總計 | `combined_bond_total` | 債券型基金總計 |
| 債券型 - 應稅 | `combined_bond_taxable` | 應稅債券型 |
| 債券型 - 市政債 | `combined_bond_municipal` | 市政工程債 |
| 大宗商品 | `combined_commodity` | 商品基金 |

### 貨幣市場基金 - 政府基金 (MMF Government Funds)

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 總計 | `mmf_gov_total` | 總投資組合證券 |
| 公債 | `mmf_gov_treasury` | 美國公債 |
| 公債 | `mmf_gov_agency` | 政府機構債務 |
| 回購 | `mmf_gov_repo_total` | 回購協議合計 |
| 回購 | `mmf_gov_repo_agency` | 政府機構回購 |
| 回購 | `mmf_gov_repo_treasury` | 公債回購 |
| 回購 | `mmf_gov_repo_other` | 其他回購 |
| 定存 | `mmf_gov_cdp` | 存單 |
| 定存 | `mmf_gov_ntd` | 不可議轉定期存款（2016-04 起） |
| 本票 | `mmf_gov_cp_total` | 商業本票合計 |
| 本票 | `mmf_gov_cp_assetbacked` | 資產支持本票 |
| 本票 | `mmf_gov_cp_financial` | 金融公司本票 |
| 本票 | `mmf_gov_cp_nonfinancial` | 非金融公司本票 |
| 其他 | `mmf_gov_otherabs` | 其他資產支持證券（2016-04 起） |
| 市政債 | `mmf_gov_muni_total` | 市政債務合計 |
| 市政債 | `mmf_gov_muni_vrdn` | 浮動利率需求票據 |
| 市政債 | `mmf_gov_muni_other` | 其他市政證券 |
| 其他 | `mmf_gov_tob` | 認購選擇權債券（2016-04 起） |
| 其他 | `mmf_gov_other_instrument` | 其他工具 |
| 其他 | `mmf_gov_icfa` | 保險公司資金協議 |
| 其他 | `mmf_gov_inv_company` | 投資公司 |
| 其他 | `mmf_gov_nonus_sov` | 非美國主權債務（2016-04 起） |
| 其他 | `mmf_gov_other_note` | 其他票據（僅至 2016-03） |
| 指標 | `mmf_gov_wam` | 加權平均到期日 |
| 指標 | `mmf_gov_wal` | 加權平均存續期 |

### 貨幣市場基金 - 優質基金 (MMF Prime Funds)

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 總計 | `mmf_prime_total` | 總投資組合證券 |
| 公債 | `mmf_prime_treasury` | 美國公債 |
| 公債 | `mmf_prime_agency` | 政府機構債務 |
| 回購 | `mmf_prime_repo_total` | 回購協議合計 |
| 回購 | `mmf_prime_repo_agency` | 政府機構回購 |
| 回購 | `mmf_prime_repo_treasury` | 公債回購 |
| 回購 | `mmf_prime_repo_other` | 其他回購 |
| 定存 | `mmf_prime_cdp` | 存單 |
| 定存 | `mmf_prime_ntd` | 不可議轉定期存款（2016-04 起） |
| 本票 | `mmf_prime_cp_total` | 商業本票合計 |
| 本票 | `mmf_prime_cp_assetbacked` | 資產支持本票 |
| 本票 | `mmf_prime_cp_financial` | 金融公司本票 |
| 本票 | `mmf_prime_cp_nonfinancial` | 非金融公司本票 |
| 其他 | `mmf_prime_otherabs` | 其他資產支持證券（2016-04 起） |
| 市政債 | `mmf_prime_muni_total` | 市政債務合計 |
| 市政債 | `mmf_prime_muni_vrdn` | 浮動利率需求票據 |
| 市政債 | `mmf_prime_muni_other` | 其他市政證券 |
| 其他 | `mmf_prime_tob` | 認購選擇權債券（2016-04 起） |
| 其他 | `mmf_prime_other_instrument` | 其他工具 |
| 其他 | `mmf_prime_icfa` | 保險公司資金協議 |
| 其他 | `mmf_prime_inv_company` | 投資公司 |
| 其他 | `mmf_prime_nonus_sov` | 非美國主權債務（2016-04 起） |
| 其他 | `mmf_prime_other_note` | 其他票據（僅至 2016-03） |
| 指標 | `mmf_prime_wam` | 加權平均到期日 |
| 指標 | `mmf_prime_wal` | 加權平均存續期 |

### 貨幣市場基金 - 免稅基金 (MMF Tax Exempt Funds)

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 總計 | `mmf_taxexempt_total` | 總投資組合證券 |
| 公債 | `mmf_taxexempt_treasury` | 美國公債 |
| 公債 | `mmf_taxexempt_agency` | 政府機構債務 |
| 回購 | `mmf_taxexempt_repo_total` | 回購協議合計 |
| 回購 | `mmf_taxexempt_repo_agency` | 政府機構回購 |
| 回購 | `mmf_taxexempt_repo_treasury` | 公債回購 |
| 回購 | `mmf_taxexempt_repo_other` | 其他回購 |
| 定存 | `mmf_taxexempt_cdp` | 存單 |
| 本票 | `mmf_taxexempt_cp_total` | 商業本票合計 |
| 本票 | `mmf_taxexempt_cp_assetbacked` | 資產支持本票 |
| 本票 | `mmf_taxexempt_cp_financial` | 金融公司本票 |
| 本票 | `mmf_taxexempt_cp_nonfinancial` | 非金融公司本票 |
| 市政債 | `mmf_taxexempt_muni_total` | 市政債務合計 |
| 市政債 | `mmf_taxexempt_muni_vrdn` | 浮動利率需求票據 |
| 市政債 | `mmf_taxexempt_muni_other` | 其他市政證券 |
| 其他 | `mmf_taxexempt_other_instrument` | 其他工具 |
| 其他 | `mmf_taxexempt_inv_company` | 投資公司 |
| 其他 | `mmf_taxexempt_tob` | 認購選擇權債券（2016-04 起） |
| 其他 | `mmf_taxexempt_other_note` | 其他票據（僅至 2016-03） |
| 指標 | `mmf_taxexempt_wam` | 加權平均到期日 |
| 指標 | `mmf_taxexempt_wal` | 加權平均存續期 |

呼叫格式：`{"source":"ici","symbols":["mf_total"]}`

---

## 資料源：`multpl`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 估值 | `sp500_pe` | S&P 500 P/E ratio（本益比） |
| 估值 | `shiller_pe` | Shiller P/E（循環調整本益比 CAPE） |
| 收益 | `sp500_earn_yield` | S&P 500 earnings yield（盈餘收益率） |
| 股息 | `sp500_div_yield` | S&P 500 dividend yield（股息收益率/殖利率） |
| 成長 | `sp500_earn_growth` | S&P 500 earnings growth（盈餘成長率） |
| 價格 | `sp500_price` | S&P 500 historical prices（歷史價格） |

呼叫格式：`{"source":"multpl","symbols":["sp500_pe"]}`

注意：Shiller 數據無 Sales 欄位，本銷比請改用 `dqydj`。

---

## 資料源：`dqydj`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 估值 | `sp500_ps` | S&P 500 price-to-sales（股價/營收比 P/S，月頻 1946 至今） |
| 估值 | `sp500_pe` | S&P 500 price-to-earnings（本益比，月頻 1871 至今） |
| 估值 | `sp500_ppe` | S&P 500 price-to-peak-earnings（高峰盈餘本益比） |
| 收益 | `sp500_earn_yield` | S&P 500 earnings yield（盈餘收益率） |
| 收益 | `sp500_peak_earn_yield` | S&P 500 peak earnings yield（高峰盈餘收益率） |
| 股息 | `sp500_div_yield` | S&P 500 dividend yield（股息收益率/殖利率） |

輔助欄位（`sub_field` 可選取）：`index_average`、`sales_per_share`、`earnings_per_share`、`dividend_per_share`、`peak_earnings_per_share`、`cpi_ppe`、`cpi_peak_earnings_per_share`、`cpi_peak_earnings_yield`

呼叫格式：`{"source":"dqydj","symbols":["sp500_ps"]}`

---

## 資料源：`moea`

經濟部出口貿易統計（外銷訂單 ） (百萬美元)。Symbol 只需商品代號，回傳自動包含所有 6 個地區。

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 化工類 | `化學品` | 化學品及關聯產品 |
| 化工類 | `塑膠、橡膠及其製品` | 塑膠與橡膠製品 |
| 紡織類 | `紡織品` | 紡織品及其製品 |
| 金屬類 | `基本金屬及其製品` | 基本金屬及加工製品 |
| 電子類 | `電子產品` | 電子零組件及設備 |
| 機械類 | `機械` | 機械設備及其零件 |
| 機械類 | `電機產品` | 電機產品及其線纜 |
| 資訊通信 | `資訊與通信產品` | 資訊與通信硬體設備 |
| 運具類 | `運輸工具及其設備` | 車輛、船舶、飛機等運具 |
| 其他 | `光學器材` | 醫療及光學器材 |
| 其他 | `礦產品` | 礦產燃料及相關製品 |
| 其他 | `其他` | 未分類其他商品 |
| 總計 | `貨品類別總計` | 所有商品類別加總（各地區的小計欄位） |

所有查詢回傳的 DataFrame 都會包含以下 6 個地區欄位：`美國`, `日本`, `中國大陸及香港`, `東協`, `歐洲`, `其他地區`

呼叫格式：`{"source":"moea","symbols":["化學品"]}`

---

## 資料源：`zillow`

Zillow 房地產市場數據，涵蓋全美 (US)、紐約 (NY)、洛杉磯 (LA) 三個地區。

| 類別 | 代號 | 中文說明 | sub_field |
|------|------|---------|-----------|
| 房價指數 | `ZHVI` | Zillow 房價指數 (Home Value Index) | `US`, `NY`, `LA` |
| 房價預測 | `ZHVF` | Zillow 房價預測 (Home Value Forecast) | `US`, `NY`, `LA` |
| 租金指數 | `ZORI` | Zillow 租金指數 (Rental Index) | `US`, `NY`, `LA` |
| 租金預測 | `ZORF` | Zillow 租金預測 (Rental Forecast) | `US` 僅全國 |
| 存貨量 | `FSIT` | 待售房屋存貨量 (For-Sale Inventory) | `US`, `NY`, `LA` |
| 成交量 | `SALCNT` | 房屋銷售量 (Sales Count) | `US`, `NY`, `LA` |
| 市場溫度 | `MRKT` | 市場溫度指數 (Market Temperature Index) | `US`, `NY`, `LA` |
| 新屋銷售 | `NCSC` | 新建房屋銷售量 (New Construction Sales Count) | `US`, `NY`, `LA` |
| 購屋收入 | `NHIN` | 購屋所需年收入 (New Homeowner Income Needed) | `US`, `NY`, `LA` |

呼叫格式：`{"source":"zillow","symbols":["ZORI"],"sub_field":"NY"}`

**注意事項：**
- `sub_field` 預設回傳全部三個地區，指定 `US`、`NY`、`LA` 可篩選單一地區
- `ZORF` 僅有全國數據，無地區數據
- 所有數據為月頻

---

## 資料源：`optioncharts`

OptionCharts 選擇權歷史數據（日頻），支援 `frequency` 參數做週線/月線/季線重採樣。

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 指數 | `$SPX` | S&P 500 Index |
| 指數 | `$NDX` | NASDAQ 100 |

可選 `sub_field`：`Close Price`, `Option Volume Total`, `Option Volume Put-Call Ratio`, `OI Total`, `OI Put-Call Ratio`

呼叫格式：`{"source":"optioncharts","symbols":["$SPX"]}`
**注意事項：**
- 原始數據為日頻，`frequency` 可設 `weekly`、`monthly`、`quarterly` 進行重採樣
- Volume 欄位按頻率累加（sum），其他欄位取最後交易日值（last）
- 資料範圍：2024-06-28 至今

---

## 資料源：`mql5`

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| PMI | `eu_markit_composite_pmi` | 歐元區 Markit 綜合 PMI（今值/預測值/前值） |
| PMI | `eu_markit_manufacturing_pmi` | 歐元區 Markit 製造業 PMI（今值/預測值/前值） |
| PMI | `china_caixin_composite_pmi` | 中國財新綜合 PMI（今值/預測值/前值） |
| PMI | `china_manufacturing_pmi` | 中國製造業 PMI（今值/預測值/前值） |
| PMI | `china_caixin_manufacturing_pmi` | 中國財新製造業 PMI（今值/預測值/前值） |
| PMI | `japan_markit_composite_pmi` | 日本 Markit 綜合 PMI（今值/預測值/前值） |
| PMI | `japan_nikkei_manufacturing_pmi` | 日本日經製造業 PMI（今值/預測值/前值） |
| PMI | `brazil_markit_composite_pmi` | 巴西 Markit 綜合 PMI（今值/預測值/前值） |
| PMI | `aus_cba_composite_pmi` | 澳洲 CBA 綜合 PMI（今值/預測值/前值） |
| PMI | `us_markit_composite_pmi` | 美國 Markit 綜合 PMI（今值/預測值/前值） 看清全美經濟全貌的終極指標|
| PMI | `us_markit_manufacturing_pmi` | 美國 Markit 製造業 PMI（今值/預測值/前值）涵蓋面更廣的中小企業視角 |
| PMI | `us_ism_manufacturing_pmi` | 美國 ISM 製造業 PMI（今值/預測值/前值） 市場敏感度最高、歷史最悠久|

呼叫格式：`{"source":"mql5","symbols":["eu_markit_composite_pmi"]}`

回傳欄位：`actual`（今值）、`forecast`（預測值）、`previous`（前值），部分日期可能為 NaN

---

## 資料源：`eulerpool`

> 資料來源：Eulerpool (https://eulerpool.com)｜AES-256-GCM 加密 API｜`curl_cffi` Chrome 指紋繞過 Cloudflare｜限流時自動 IP 輪換

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| ISM 製造業 | `ism_mfg_deliveries` | ISM 製造業 - 供應商交貨 |
| ISM 製造業 | `ism_mfg_supplier_deliveries` | ISM 製造業 - 供應商交貨（`ism_mfg_deliveries` 的別名，相同數據） |
| ISM 製造業 | `ism_mfg_business_activity` | ISM 製造業 - 商務活動 |
| ISM 製造業 | `ism_mfg_new_orders` | ISM 製造業 - 新訂單 |
| ISM 製造業 | `ism_mfg_employment` | ISM 製造業 - 就業 |
| ISM 製造業 | `ism_mfg_inventory` | ISM 製造業 - 庫存 |
| ISM 製造業 | `ism_mfg_prices` | ISM 製造業 - 價格 |
| ISM 服務業 | `ism_svc_business_activity` | ISM 服務業 - 商務活動 |
| ISM 服務業 | `ism_svc_new_orders` | ISM 服務業 - 新訂單 |
| ISM 服務業 | `ism_svc_employment` | ISM 服務業 - 就業 |
| 工業 | `ind_production_yoy` | 工業生產年增率 (YoY) |
| 信心 | `business_confidence` | 商業信心指數 |

> 數值 >50 = 擴張（交貨加快），<50 = 收縮。資料範圍：2012 年至今，每月更新。批量查詢間隔 8~15 秒隨機延遲。

呼叫格式：`{"source":"eulerpool","symbols":["ism_mfg_deliveries"]}`

回傳欄位：`value`（單一數值，DatetimeIndex）

---

## 資料源：`investing`

底層：`cloudscraper` 繞過 Cloudflare 調用 investing.com API。免 API key。以 `period=MAX` 回傳全部歷史（不受 160 筆限制）。

### 主權 CDS 5Y

| 代號 | 說明 |
|------|------|
| `us_cds_5y` | 美國 |
| `uk_cds_5y` | 英國 |
| `germany_cds_5y` | 德國 |
| `france_cds_5y` | 法國 |
| `italy_cds_5y` | 義大利 |
| `spain_cds_5y` | 西班牙 |
| `japan_cds_5y` | 日本 |
| `australia_cds_5y` | 澳洲 |
| `canada_cds_5y` | 加拿大 |
| `switzerland_cds_5y` | 瑞士 |
| `china_cds_5y` | 中國 |
| `india_cds_5y` | 印度 |
| `south_korea_cds_5y` | 南韓 |
| `brazil_cds_5y` | 巴西 |
| `mexico_cds_5y` | 墨西哥 |
| `saudi_arabia_cds_5y` | 沙烏地阿拉伯 |
| `turkey_cds_5y` | 土耳其 |
| `south_africa_cds_5y` | 南非 |
| `indonesia_cds_5y` | 印尼 |
| `egypt_cds_5y` | 埃及 |
| `israel_cds_5y` | 以色列 |

### 金融機構 CDS 5Y

| 代號 | 說明 |
|------|------|
| `bofa_cds_5y` | 美國銀行 |
| `goldman_sachs_cds_5y` | 高盛 |
| `morgan_stanley_cds_5y` | 摩根士丹利 |
| `citigroup_cds_5y` | 花旗集團 |

頻率：`daily`（預設）、`weekly`、`monthly`
回傳欄位：`value`（close），`sub_field` 可選 `open`/`high`/`low`/`close`

呼叫格式：`{"source":"investing","symbols":["us_cds_5y"]}`

---

## 資料源：`investing_pmi`

底層：Camofox 瀏覽器（SVG chart tooltip 提取）。免 API key，需要 Camofox 瀏覽器服務（`http://127.0.0.1:9377`）。無資料點上限，1970 年至今每月更新。

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 美國 PMI | `us_ism_manufacturing_pmi` | ISM 製造業 PMI |
| 美國 PMI | `us_ism_services_pmi` | ISM 服務業 PMI |
| 美國 PMI | `us_markit_manufacturing_pmi` | Markit 製造業 PMI |
| 美國 PMI | `us_markit_services_pmi` | Markit 服務業 PMI |
| 美國 PMI | `us_markit_composite_pmi` | Markit 綜合 PMI |
| 美國 PMI | `us_chicago_pmi` | 芝加哥 PMI |
| 美國 PMI | `us_ism_manufacturing_prices` | ISM 製造業價格指數 |
| 中國 PMI | `china_manufacturing_pmi` | 中國製造業 PMI |
| 中國 PMI | `china_non_manufacturing_pmi` | 中國非製造業 PMI |
| 中國 PMI | `china_composite_pmi` | 中國綜合 PMI |
| 中國 PMI | `china_caixin_manufacturing_pmi` | 財新中國製造業 PMI |
| 中國 PMI | `china_caixin_services_pmi` | 財新中國服務業 PMI |
| 德國 PMI | `germany_markit_services_pmi` | 德國服務業 PMI |
| 英國 PMI | `uk_markit_manufacturing_pmi` | 英國製造業 PMI |
| 沙烏地 PMI | `saudi_arabia_markit_composite_pmi` | 沙烏地阿拉伯綜合 PMI |

呼叫格式：`{"source":"investing_pmi","symbols":["us_ism_manufacturing_pmi"]}`

**注意事項：**
- 從 SVG chart tooltip 提取，無需路徑解析或座標校準
- 僅支援已確認 event ID 的 symbol（上表所列）；未確認者需先呼叫 `update_event_id()`
- 首次查詢約需 5-8 秒（瀏覽器啟動 + 圖表渲染）

---

## 資料源：`jpInterTransactions`

日本財務省國際證券交易統計（週頻，單位：億日元）。`sub_field` 可用於選取單一欄位。

| 類別 | 代號 | 說明 |
|------|------|------|
| 全部 | `all` | 全部資料（唯一 symbol） |

**回傳欄位：** 18 個欄位，格式為 `{outward|inward}_{equity|lt_debt|st_debt}_{acq|dis|net}`

**主要欄位速查：**

| 欄位 | 說明 |
|------|------|
| `outward_equity_net` | 日本對外股票投資淨額 |
| `outward_lt_debt_net` | 日本對外長期債券投資淨額 |
| `outward_st_debt_net` | 日本對外短期債券投資淨額 |
| `inward_equity_net` | 外資對日本股票投資淨額 |
| `inward_lt_debt_net` | 外資對日本長期債券投資淨額 |
| `inward_st_debt_net` | 外資對日本短期債券投資淨額 |

呼叫格式：`{"source":"jpInterTransactions","symbols":["all"]}`

**注意事項：**
- 無需安裝額外依賴
- 資料範圍：2005-01 至今，每週更新
- 日期以每週結束日（週六）標記

---

## 資料源：`cftc`

CFTC Commitments of Traders (COT) 期貨持倉分佈報告（週頻，每週二數據，週五發布）。免 API key。

### 常用合約代號（contract_market_name）

> 使用 `search_contracts(keyword)` 可搜尋完整合約清單。

#### 貴金屬 / 能源 / 農產品（Disaggregated 報告）

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 貴金屬 | `GOLD` | COMEX 黃金 |
| 貴金屬 | `SILVER` | COMEX 白銀 |
| 貴金屬 | `PLATINUM` | NYMEX 鉑金 |
| 能源 | `CRUDE OIL, LIGHT SWEET-WTI` | WTI 原油 (ICE) |
| 能源 | `CRUDE OIL, BRENT` | 布蘭特原油 (NYMEX) |
| 能源 | `NAT GAS` | 天然氣 (NYMEX) |
| 能源 | `GASOLINE RBOB` | RBOB 汽油 |
| 農產品 | `CORN` | CBOT 玉米 |
| 農產品 | `WHEAT-SRW` | CBOT 軟紅冬小麥 |
| 農產品 | `SOYBEANS` | CBOT 大豆 |
| 農產品 | `COTTON NO. 2` | ICE 棉花 |
| 金屬 | `COPPER` | COMEX 銅 |

#### 金融期貨（TFF 報告，自動路由）

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| 匯率 | `EURO FX` | 歐元兌美元 (CME) |
| 匯率 | `JPY` | 日元兌美元 (CME) |
| 匯率 | `BRITISH POUND` | 英鎊兌美元 (CME) |
| 匯率 | `SWISS FRANC` | 瑞士法郎 (CME) |
| 匯率 | `AUSTRALIAN DOLLAR` | 澳元 (CME) |
| 匯率 | `MEXICAN PESO` | 墨西哥披索 (CME) |
| 匯率 | `CANADIAN DOLLAR` | 加元 (CME) |
| 匯率 | `CHINESE YUAN` | 離岸人民幣 (CME) |
| 利率 | `US T-BOND` | 美國長期國債期貨 (CBOT) |
| 利率 | `US T-NOTE` | 美國中期國債期貨 (CBOT) |
| 利率 | `FED FUNDS` | 聯邦基金期貨 (CME) |
| 股指 | `S&P 500` | S&P 500 期貨 (CME) |
| 股指 | `NASDAQ 100` | NASDAQ 100 期貨 (CME) |
| 股指 | `DOW JONES IND AVG` | 道瓊工業指數期貨 (CME) |
| 波動率 | `VIX` | VIX 期貨 (CBOE) |

呼叫格式：`{"source":"cftc","symbols":["GOLD"]}`

**回傳欄位（Disaggregated）：**

| 欄位 | 說明 |
|------|------|
| `open_interest` | 總未平仓合約數 |
| `managed_money_long` / `_short` / `_spread` | 投機基金（Managed Money）持倉 |
| `producer_long` / `_short` | 產業避險者（Producer/Merchant）持倉 |
| `swap_dealer_long` / `_short` / `_spread` | 掉期交易商持倉 |
| `other_reportable_long` / `_short` / `_spread` | 其他可報告交易者持倉 |
| `nonreportable_long` / `_short` | 不可報告（小額）交易者持倉 |

**回傳欄位（TFF）：**

| 欄位 | 說明 |
|------|------|
| `open_interest` | 總未平仓合約數 |
| `leveraged_funds_long` / `_short` / `_spread` | 對沖基金/槓桿基金持倉 |
| `asset_manager_long` / `_short` / `_spread` | 資產管理人/機構持倉 |
| `dealer_intermediary_long` / `_short` / `_spread` | 交易商/中介持倉 |
| `other_reportable_long` / `_short` / `_spread` | 其他可報告交易者持倉 |

**回傳欄位（Legacy）：**

| 欄位 | 說明 |
|------|------|
| `noncommercial_long` / `_short` / `_spread` | 投機者（Non-Commercial）持倉 |
| `commercial_long` / `_short` | 避險者（Commercial）持倉 |

**注意事項：**
- Symbol 為 CFTC 的 `contract_market_name`（大寫英文），非 Yahoo 代號
- 自動路由：商品→Disaggregated，金融→TFF，找不到→Legacy
- 可用 `frequency` 強制指定報告類型：`"disagg_fut"`, `"disagg_comb"`, `"tff_fut"`, `"tff_comb"`, `"legacy_fut"`, `"legacy_comb"`
- 可用 `sub_field` 選取單一欄位（如 `"managed_money_long"`）
- 資料範圍：Disaggregated/TFF 自 2006-06；Legacy 自 1986-01
- 搜尋合約名稱：`from financial_data_query.sources.cftc_cot import search_contracts; search_contracts("GOLD")`
- 無需安裝額外依賴（僅用 requests）

## 資料源：`macrotrends`

Macrotrends.net 信用利差數據（日頻，1996 至今）。需要 Chrome 瀏覽器通過 Cloudflare。

| Symbol | 說明 |
|--------|------|
| `bb_high_yield_oas` | ICE BofA BB & Lower 高收益債 OAS（%） |
| `ccc_high_yield_oas` | ICE BofA CCC & Lower 高收益債 OAS（%） |

**回傳欄位：**

| 欄位 | 說明 |
|------|------|
| `date` | 日頻日期 |
| `value` | OAS 利差（%） |

**注意事項：**
- 需要 `pip install financial-data-query[macrotrends]`
- 每日本地快取（`/tmp/financial_data_query/macrotrends_{pageId}.json`），同日後續查詢不開瀏覽器
- Cloudflare 保護，headless Chrome 會被擋；無顯示器需 `xvfb-run`
- 批量查詢共用瀏覽器 session

---

## 資料源：`gdpnow`

Atlanta Fed GDPNow 對美國實質 GDP 的 nowcast 完整歷史（組合 TrackingArchives + TrackingHistory）。免 API key。

> 每一列 = 一個「預測日期」對某「目標季度」的 nowcast。index `date` 為**預測發布日期**，另含 `quarter` 欄位（`YYYYQn`）標示目標季度。`start`/`end` 篩選預測日期。

| 類別 | 代號 | 中文說明 |
|------|------|---------|
| headline | `gdp_nowcast` | GDP Nowcast（實質 GDP 年增率預估，%） |
| 消費 | `pce`, `pce_goods`, `pce_services` | PCE 及其商品/服務（%） |
| 投資 | `gpdi`, `fixed_investment`, `business_fixed_investment`, `equipment`, `ip_products`, `structures`, `residential` | 民間投資各成分（%） |
| 政府 | `government`, `federal`, `state_local` | 政府支出各層（%） |
| 對外 | `imports`, `goods_imports`, `services_imports`, `exports`, `goods_exports`, `services_exports` | 進出口各成分（%） |
| 存量 | `net_exports_current`, `net_exports_previous`, `change_net_exports`, `prev_change_inventories`, `curr_change_inventories`, `change_inventory_investment` | 淨出口/存貨存量與變動（$Bil） |
| 最終銷售 | `final_sales`, `final_sales_domestic`, `final_sales_private_domestic` | 最終銷售各口徑（%） |
| 對照 | `bea_advance_estimate`, `forecast_error`, `days_until_advance`, `advance_estimate_date`, `data_releases` | BEA 初值/預測誤差等（僅已完成季度） |

呼叫格式：`{"source":"gdpnow","symbols":["gdp_nowcast"]}`

**注意事項：**
- 需要 `pip install financial-data-query[gdpnow]`（python-calamine）
- 1 天磁碟快取（`/tmp/financial_data_query/gdpnow.xlsx`）
- 回傳欄位：`date`（預測日期）, `quarter`（`YYYYQn`）, `value`（依 symbol 附加 `value_pct`/`value_usd_billion` 等單位）
- 詳見 `refs/gdpnow.md`

---

## 資料源：`fearGreedIndex`

CNN 恐慌贪婪指数（Fear & Greed Index）。透過 CNN 官方 dataviz JSON API 取得，免 API key。歷史序列**最長約 5 年**（date 參數端點回溯），每日更新。

| Symbol | 說明 |
|--------|------|
| `current` | 當前快照（單列）：總分/評級、各期前值、七成分當前分數與評級 |
| `fear_greed` | 恐慌贪婪总指数歷史（`value` = 0–100 分數） |
| `market_volatility_vix` | 成分歷史：VIX 波動率（原始指標值，index_pts） |
| `market_momentum_sp500` | 成分歷史：S&P 500 對 125 日均線（原始點位） |
| `junk_bond_demand` | 成分歷史：垃圾債利差（原始利差，pct） |
| `stock_price_strength` | 成分歷史：股價強度（52 週高低比值，ratio） |
| `stock_price_breadth` | 成分歷史：股價廣度（McClellan 指數，index_pts） |
| `put_call_options` | 成分歷史：看跌/看涨期權比（ratio） |
| `safe_haven_demand` | 成分歷史：避险需求（股債 20 日報酬比，ratio） |
| `market_volatility_vix_50` / `market_momentum_sp125` | CNN 另附的替代序列 |

**回傳欄位：**
- 歷史序列：`date`, `value`（依 symbol 附加 `value_score_0_100`/`value_index_pts`/`value_pct`/`value_ratio`）, `rating`（fear/greed 評級）
- `current`：`score_0_100`, `rating`, `previous_{close,1_week,1_month,1_year}_0_100`, `<成分>_score_0_100`, `<成分>_rating`

呼叫格式：`{"source":"fearGreedIndex","symbols":["current"]}`

**注意事項：**
- 免安裝額外依賴（僅用 `requests`）；程序內快取（依解析後的日期窗口分鍵，同一次執行不重複抓）
- 歷史最長約 5 年（CNN rolling window）；未指定 `start` 預設取最大窗口，早於下限的 `start` 會被鉗制。需 2011 年起長歷史請用社群存檔（whit3rabbit/fear-greed-data）
- ⚠️ 成分 symbol 的 `value` 是**原始指標值**（VIX 點位、S&P 500 點位、利差…），**非** 0–100 子分數；各成分 0–100 子分數僅在 `current` 快照以 `<成分>_score_0_100` 提供
- `rating` 欄位為該時點的 fear/greed 定性評級（extreme fear…extreme greed）
- 詳見 `refs/fear_greed_index.md`

