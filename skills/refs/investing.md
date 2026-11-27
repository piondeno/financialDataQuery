# Investing.com CDS 5Y

底層：`cloudscraper` 繞過 Cloudflare，直接調用 investing.com API
免 API key

資料來源：https://www.investing.com/rates-bonds/world-cds

## 安裝

```bash
pip install -e ".[investing]"
```

## 商品代號

### 主權 CDS

| 代號 | 說明 |
|------|------|
| `us_cds_5y` | 美國 5 年期 CDS |
| `uk_cds_5y` | 英國 5 年期 CDS |
| `germany_cds_5y` | 德國 5 年期 CDS |
| `france_cds_5y` | 法國 5 年期 CDS |
| `italy_cds_5y` | 義大利 5 年期 CDS |
| `spain_cds_5y` | 西班牙 5 年期 CDS |
| `japan_cds_5y` | 日本 5 年期 CDS |
| `australia_cds_5y` | 澳洲 5 年期 CDS |
| `canada_cds_5y` | 加拿大 5 年期 CDS |
| `switzerland_cds_5y` | 瑞士 5 年期 CDS |
| `china_cds_5y` | 中國 5 年期 CDS |
| `india_cds_5y` | 印度 5 年期 CDS |
| `south_korea_cds_5y` | 南韓 5 年期 CDS |
| `brazil_cds_5y` | 巴西 5 年期 CDS |
| `mexico_cds_5y` | 墨西哥 5 年期 CDS |
| `saudi_arabia_cds_5y` | 沙烏地 5 年期 CDS |
| `turkey_cds_5y` | 土耳其 5 年期 CDS |
| `south_africa_cds_5y` | 南非 5 年期 CDS |
| `indonesia_cds_5y` | 印尼 5 年期 CDS |
| `egypt_cds_5y` | 埃及 5 年期 CDS |
| `israel_cds_5y` | 以色列 5 年期 CDS |

### 金融機構 CDS

| 代號 | 說明 |
|------|------|
| `bofa_cds_5y` | 美國銀行 5 年期 CDS |
| `goldman_sachs_cds_5y` | 高盛 5 年期 CDS |
| `morgan_stanley_cds_5y` | 摩根士丹利 5 年期 CDS |
| `citigroup_cds_5y` | 花旗集團 5 年期 CDS |

## 頻率

| 參數 | 說明 |
|------|------|
| `daily` (預設) | 日資料，回傳全部歷史（2008 年起） |
| `weekly` | 週資料 |
| `monthly` | 月資料 |

## 回傳欄位

`sub_field` 可選：`open`, `high`, `low`, `close`（預設 `close`）

以 `period=MAX` 請求，回傳全部可用歷史資料。

## 使用範例

```python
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
