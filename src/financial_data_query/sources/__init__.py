from financial_data_query.registry import Registry
from financial_data_query.sources.yahoo import YahooFetcher
from financial_data_query.sources.fred import FredFetcher

try:
    from financial_data_query.sources.stooq import StooqFetcher
    Registry.register(StooqFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.tw_ndc import TwEcoFetcher, TwPmiFetcher
    Registry.register(TwEcoFetcher)
    Registry.register(TwPmiFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.moeab import MoeaFetcher
    Registry.register(MoeaFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.finra_margin import FinraMarginFetcher
    Registry.register(FinraMarginFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.ici import IciFetcher
    Registry.register(IciFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.macroMicro import MacroMicroFetcher
    Registry.register(MacroMicroFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.us_treasury import UsTreasuryFetcher
    Registry.register(UsTreasuryFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.multpl import MultplFetcher
    Registry.register(MultplFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.akshare import AkShareFetcher
    Registry.register(AkShareFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.zillow import ZillowFetcher
    Registry.register(ZillowFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.optioncharts import OptionchartsFetcher
    Registry.register(OptionchartsFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.mql5 import Mql5Fetcher
    Registry.register(Mql5Fetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.eulerpool import EulerpoolFetcher
    Registry.register(EulerpoolFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.investing import InvestingFetcher
    Registry.register(InvestingFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.investing_pmi import InvestingPmiFetcher
    Registry.register(InvestingPmiFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.jp_inter_transactions import JpInterTransactionsFetcher
    Registry.register(JpInterTransactionsFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.cftc_cot import CftcCotFetcher
    Registry.register(CftcCotFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.macrotrends import MacrotrendsFetcher
    Registry.register(MacrotrendsFetcher)
except ImportError:
    pass

try:
    from financial_data_query.sources.fear_greed_index import FearGreedIndexFetcher
    Registry.register(FearGreedIndexFetcher)
except ImportError:
    pass

Registry.register(YahooFetcher)
Registry.register(FredFetcher)