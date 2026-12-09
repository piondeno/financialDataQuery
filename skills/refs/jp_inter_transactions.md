# 日本 MOF 國際證券交易 (`"jpInterTransactions"`)

日本財務省發布的對外/對內證券投資交易統計（週資料），單位為億日元。

資料來源: https://www.mof.go.jp/policy/international_policy/reference/itn_transactions_in_securities/
資料範圍: 2005-01 至今，每週更新（通常落後 1-2 週）

## 安裝

基本安裝已包含，無需額外依賴。

## Symbols

| Symbol | 說明 |
|--------|------|
| `all` | 全部資料（唯一 symbol） |

## 回傳欄位

| 欄位 | 說明 |
|------|------|
| `outward_equity_acq` | 對外證券投資 - 股票 - 取得 |
| `outward_equity_dis` | 對外證券投資 - 股票 - 處分 |
| `outward_equity_net` | 對外證券投資 - 股票 - 淨額 |
| `outward_lt_debt_acq` | 對外證券投資 - 長期債券 - 取得 |
| `outward_lt_debt_dis` | 對外證券投資 - 長期債券 - 處分 |
| `outward_lt_debt_net` | 對外證券投資 - 長期債券 - 淨額 |
| `outward_st_debt_acq` | 對外證券投資 - 短期債券 - 取得 |
| `outward_st_debt_dis` | 對外證券投資 - 短期債券 - 處分 |
| `outward_st_debt_net` | 對外證券投資 - 短期債券 - 淨額 |
| `inward_equity_acq` | 對內證券投資 - 股票 - 取得 |
| `inward_equity_dis` | 對內證券投資 - 股票 - 處分 |
| `inward_equity_net` | 對內證券投資 - 股票 - 淨額 |
| `inward_lt_debt_acq` | 對內證券投資 - 長期債券 - 取得 |
| `inward_lt_debt_dis` | 對內證券投資 - 長期債券 - 處分 |
| `inward_lt_debt_net` | 對內證券投資 - 長期債券 - 淨額 |
| `inward_st_debt_acq` | 對內證券投資 - 短期債券 - 取得 |
| `inward_st_debt_dis` | 對內證券投資 - 短期債券 - 處分 |
| `inward_st_debt_net` | 對內證券投資 - 短期債券 - 淨額 |

**說明：**
- `outward` = 日本投資者對外投資（買入外國證券）
- `inward` = 外國投資者對日本投資（買入日本證券）
- `net` = `acq` (取得) - `dis` (處分)，正值 = 淨買入，負值 = 淨賣出
- 單位：億日元（100 million Yen）

## 參數

| 參數 | 說明 |
|------|------|
| `start` / `end` | 日期 `YYYY-MM-DD` |
| `sub_field` | 指定單一欄位 |

`frequency` 不適用（固定週頻）。

## 使用範例

```python
from financial_data_query import query

# 查詢全部資料
result = query("jpInterTransactions", "all")

# 指定日期範圍
result = query("jpInterTransactions", "all", start="2025-01-01", end="2025-12-31")

# 指定欄位：日本投資者對外淨買入股票
result = query("jpInterTransactions", "all", sub_field="outward_equity_net")

# 外國投資者對日本債券投資
result = query("jpInterTransactions", "all", sub_field="inward_lt_debt_net")
```

## 注意事項

- 每次查詢下載完整 CSV（約 1100+ 行），資料量小
- **1 天磁碟快取**：CSV 存放於 `/tmp/financial_data_query/jpInterTransactions.csv`，當日有效；同日後續查詢不重新下載
- 資料為週頻，日期以每週結束日（週六）標記
- 最小日期：2005-01-08
