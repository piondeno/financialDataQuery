import json
import time

import pandas as pd
import requests

from financial_data_query.base import DataSourceFetcher, validate_symbol
from financial_data_query.errors import FetchError

_CAMOFOX_ENDPOINT = "http://127.0.0.1:9377"
_USER_ID = "investing_pmi"
_BASE_URL = "https://hk.investing.com/economic-calendar"

_SYMBOL_MAP: dict[str, tuple[str, int] | None] = {
    # ── United States ──
    "us_ism_manufacturing_pmi": ("ism-manufacturing-pmi", 173),
    "us_ism_services_pmi": ("ism-non-manufacturing-pmi", 910),
    "us_markit_manufacturing_pmi": ("manufacturing-pmi", 829),
    "us_markit_services_pmi": ("services-pmi", 1062),
    "us_markit_composite_pmi": ("s-p-global-composite-pmi", 1492),
    "us_chicago_pmi": ("chicago-pmi", 212),
    "us_ism_manufacturing_prices": ("ism-manufacturing-prices", 174),
    # ── China ──
    "china_manufacturing_pmi": ("china-manufacturing-pmi", 750),
    "china_non_manufacturing_pmi": ("china-non-manufacturing-pmi", 756),
    "china_composite_pmi": ("chinese-composite-pmi", 1913),
    "china_caixin_manufacturing_pmi": ("caixin-manufacturing-pmi", 2135),
    "china_caixin_services_pmi": ("caixin-services-pmi", 2136),
    "china_caixin_composite_pmi": None,
    # ── Eurozone (MQL5 compat) ──
    "eu_markit_manufacturing_pmi": None,
    "eu_markit_services_pmi": None,
    "eu_markit_composite_pmi": None,
    # ── Major Europe ──
    "germany_markit_manufacturing_pmi": None,
    "germany_markit_services_pmi": ("hcob-germany-services-pmi", 140),
    "france_markit_manufacturing_pmi": None,
    "france_markit_services_pmi": None,
    "uk_markit_manufacturing_pmi": ("s-p-global-manufacturing-pmi", 204),
    "uk_markit_services_pmi": None,
    # ── Asia-Pacific ──
    "japan_markit_manufacturing_pmi": None,
    "japan_markit_composite_pmi": None,
    "india_markit_manufacturing_pmi": None,
    "india_markit_services_pmi": None,
    "south_korea_markit_manufacturing_pmi": None,
    "aus_cba_composite_pmi": None,
    # ── Other major (MQL5 compat) ──
    "brazil_markit_composite_pmi": None,
    "saudi_arabia_markit_composite_pmi": ("saudi-arabia-s-p-global-composite-pmi", 1636),
}


def _camofox_api(method: str, path: str, body: dict | None = None) -> dict:
    url = f"{_CAMOFOX_ENDPOINT}{path}"
    kwargs: dict = {"timeout": 30}
    if body is not None:
        kwargs["json"] = body
    try:
        resp = requests.request(method, url, **kwargs)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        raise FetchError(f"Camofox API error ({method} {path}): {e}") from e


class InvestingPmiFetcher(DataSourceFetcher):
    source_name = "investing_pmi"
    _fetches_full_data = True

    def __init__(self):
        self._tab_id: str | None = None

    # ── public API ──────────────────────────────────

    def fetch(
        self,
        symbol: str,
        start: str | None = None,
        end: str | None = None,
        sub_field: str | None = None,
        frequency: str | None = None,
    ) -> pd.DataFrame:
        validate_symbol(symbol, _SYMBOL_MAP, self.source_name)

        slug_id = _SYMBOL_MAP[symbol]
        if slug_id is None:
            raise FetchError(
                f"Symbol '{symbol}' does not have a confirmed investing.com "
                "event ID yet. Set it via update_event_id()."
            )
        slug, event_id = slug_id
        url = f"{_BASE_URL}/{slug}-{event_id}"

        data = self._fetch_pmi_data(url)
        df = self._build_dataframe(data)

        if start:
            df = df[df.index >= pd.Timestamp(start)]
        if end:
            df = df[df.index <= pd.Timestamp(end)]
        return df

    def warmup(self) -> None:
        status = _camofox_api("GET", "/")
        if not status.get("running") or not status.get("browserRunning"):
            _camofox_api("POST", "/start")
            time.sleep(2)

    def shutdown(self) -> None:
        if self._tab_id is not None:
            try:
                _camofox_api("DELETE", f"/tabs/{self._tab_id}?userId={_USER_ID}")
            except FetchError:
                pass
            self._tab_id = None

    @staticmethod
    def update_event_id(symbol: str, slug: str, event_id: int) -> None:
        _SYMBOL_MAP[symbol] = (slug, event_id)

    # ── Camofox browser helpers ─────────────────────

    def _ensure_tab(self, url: str) -> str:
        if self._tab_id is not None:
            try:
                _camofox_api("DELETE", f"/tabs/{self._tab_id}?userId={_USER_ID}")
            except FetchError:
                pass
        result = _camofox_api(
            "POST",
            "/tabs",
            {"userId": _USER_ID, "sessionKey": "default", "url": url},
        )
        self._tab_id = result["tabId"]
        time.sleep(3)
        return self._tab_id

    def _evaluate(self, expression: str) -> any:
        if self._tab_id is None:
            raise FetchError("No active tab. Call _ensure_tab() first.")
        result = _camofox_api(
            "POST",
            f"/tabs/{self._tab_id}/evaluate",
            {"userId": _USER_ID, "expression": expression},
        )
        return result.get("result")

    # ── Data extraction ─────────────────────────────

    def _fetch_pmi_data(self, url: str) -> list[dict]:
        self.warmup()
        tab_id = self._ensure_tab(url)
        self._click_max_range()
        time.sleep(2)
        return self._extract_via_tooltip()

    def _click_max_range(self) -> None:
        self._evaluate(
            "(function(){"
            "var btns = document.querySelectorAll('button');"
            "for(var i=0;i<btns.length;i++){"
            "if(btns[i].textContent.trim()==='最長'){"
            "btns[i].click();"
            "return true;"
            "}}"
            "return false;"
            "})()"
        )

    def _extract_via_tooltip(self) -> list[dict]:
        result = self._evaluate("""
(function(){
var pts=document.querySelectorAll('.highcharts-series-0 .highcharts-point');
if(!pts.length)return '[]';

pts[0].dispatchEvent(new MouseEvent('mouseover',{bubbles:true,clientX:100,clientY:100}));
var divs=document.querySelectorAll('div');
var tip=null;
for(var i=0;i<divs.length;i++){if(divs[i].className==='highcharts-tooltip'){tip=divs[i];break;}}
if(!tip)return '[]';

function parseTip(t){
  if(!t)return null;
  var l=t.split('\\n').map(function(s){return s.trim();}).filter(Boolean);
  if(l.length<2)return null;
  var m=l[0].match(/(\\d{4})\\u5e74(\\d{1,2})\\u6708(\\d{1,2})\\u65e5/);
  if(!m)return null;
  var date=m[1]+'-'+m[2].padStart(2,'0')+'-'+m[3].padStart(2,'0');
  var a=l[1].match(/\\u5be6\\u969b\\s*([\\d.]+)/);
  if(!a)return null;
  return {date:date,value:parseFloat(a[1])};
}

var out=[];
for(var i=0;i<pts.length;i++){
  pts[i].dispatchEvent(new MouseEvent('mouseover',{bubbles:true,clientX:100,clientY:100}));
  var p=parseTip(tip.textContent);
  if(p)out.push(p);
}
return JSON.stringify(out);
})()
""")
        data = json.loads(result) if isinstance(result, str) else []
        data.sort(key=lambda r: r["date"])
        return data

    @staticmethod
    def _build_dataframe(data: list[dict]) -> pd.DataFrame:
        if not data:
            return pd.DataFrame(columns=["value"])
        df = pd.DataFrame(data)
        df.set_index("date", inplace=True)
        df.index = pd.to_datetime(df.index)
        df.index.name = "date"
        return df
