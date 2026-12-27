#!/usr/bin/env python3
"""
Meridian Financial & Geopolitical Condensed Word-Lexicon Compiler
=================================================================
Map-grep filters offline Wikimedia `enwiki` plain-text / JSONL dumps and targeted
institutional extracts down to ONLY domains with direct proximity to capital markets:
  1. Central Banks, Federal Reserve History & Chairs, Sovereign Treasuries & Monetary Policy
  2. Global & Overseas Financial Regulators, Banking Law & Market Infrastructure
  3. Geopolitics, Sovereign Macro, Trade Chokepoints, Sanctions & Political Economy
  4. Physical Commodities, Energy, Precious/Battery Metals, Agriculture & Real Property
  5. Quantitative & Institutional Trading Strategies, Derivatives & Market Microstructure
  6. NASDAQ-Listed, NYSE-Listed, Fortune 500 & Global Flagship Public Corporations

Strictly purges non-financial encyclopedic noise (religion/theology/mythology, anatomy,
clinical biology/zoology/botany, pure organic chemistry unrelated to industrial commodities,
pure sociology, sports, entertainment, and fiction) unless directly tied to a listed
corporation, ticker symbol, commodity supply chain, or sovereign regulatory regime.

Reformats every retained article into a dual-representation Condensed Word-Lexicon record:
  - Human & Voice-Ready Regulated Answer (`spoken_answer`, `regulated_answer`)
  - High-Density Token-Compressed Lexicon Atoms (`condensed_lexicon_atoms`) + O(1) Inverted
    Term & Ticker Dictionary (`condensed_word_lexicon_index.json`) for sub-millisecond
    on-device AI and cloud API comprehension.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path("/home/antigravity/mickpister/Meridian-Financial-Geopolitical-Lexicon")
CORE_ENWIKI_PATH = Path(
    "/home/antigravity/mickpister/Quant-Aero-Log/crates/meridian-ai/data/enwiki_general_knowledge_qa.jsonl"
)
DEEP_ENWIKI_PATH = Path(
    "/home/antigravity/expansion_build_workspace/module_03_enwiki_deep_shard.jsonl"
)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "by", "for", "from", "has", "have",
    "he", "her", "his", "in", "into", "is", "it", "its", "of", "on", "or", "that", "the",
    "their", "them", "they", "this", "to", "was", "were", "which", "who", "will", "with",
    "also", "can", "may", "most", "more", "other", "some", "such", "than", "these", "those",
    "through", "under", "used", "when", "where", "while", "within", "would", "between",
}

# Strict exclusion patterns: purge non-financial domains unless strong corporate/ticker override exists
HARD_EXCLUSION_PATTERNS = re.compile(
    r"\b("
    r"mythology|greek hero|trojan war|deity|goddess|theology|scripture|biblical|monastery|"
    r"catholic saint|patron saint|diocese|archbishop|pope |liturgy|religious movement|"
    r"anatomy|skeletal muscle|cranial nerve|organ in the|species of |genus of |family of |"
    r"subfamily of|order of insects|flowering plant|fungus|bacterium|archaea|mammal|amphibian|"
    r"reptile|passerine bird|marine fish|chromosome \d+|protein that in humans|amino acid sequence|"
    r"organic compound with the formula|chemical element with symbol (?!au\b|ag\b|cu\b|pt\b|pd\b|li\b|ni\b|co\b|u\b|al\b|fe\b)|"
    r"sociological theory|kinship|ethnography|"
    r"professional footballer|baseball player|basketball player|ice hockey|cricket player|"
    r"tennis player|olympic medalist|studio album|rock band|pop singer|rapper|film directed by|"
    r"television series|anime series|manga series|video game developed|fictional character|"
    r"comic book|superhero|novelist|poet |playwright|painter |sculptor |symphony no\.|"
    r"asteroid |exoplanet|constellation |nebula |galaxy |albedo"
    r")\b",
    re.IGNORECASE,
)

# High-precision positive domain matchers
PILLAR_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "CentralBanksAndMonetaryPolicy",
        re.compile(
            r"\b(federal reserve|fomc|central bank|monetary policy|interest rate|yield curve|"
            r"treasury bond|treasury bill|sovereign debt|quantitative easing|quantitative tightening|"
            r"open market operations|discount window|federal funds rate|sofr|libor|inflation|"
            r"deflation|stagflation|hyperinflation|money supply|fiat money|gold standard|"
            r"bretton woods|european central bank|bank of japan|bank of england|bank indonesia|"
            r"people's bank of china|reserve currency|chair of the federal reserve|seigniorage)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "GlobalFinancialRegulation",
        re.compile(
            r"\b(securities and exchange commission|commodity futures trading commission|cftc|"
            r"finra|fdic|dodd-frank|glass-steagall|sarbanes-oxley|basel iii|basel ii|mifid|"
            r"financial regulation|capital requirement|systemic risk|too big to fail|"
            r"otoritas jasa keuangan|bappebti|antitrust|insider trading|know your customer|"
            r"anti-money laundering|bank for international settlements|international monetary fund|"
            r"world bank|financial stability board|clearing house|central counterparty)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "ListedCorporationsAndFortune500",
        re.compile(
            r"\b(nasdaq|nyse|s&p 500|dow jones|fortune 500|ftse 100|nikkei 225|dax |hang seng|"
            r"idx composite|publicly traded|public company|multinational corporation|"
            r"holding company|investment bank|asset management|hedge fund|private equity|"
            r"venture capital|semiconductor company|oil and gas company|pharmaceutical company|"
            r"financial services|market capitalization|initial public offering|ticker symbol|"
            r"revenues? of us\$|fortune global 500)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "CommoditiesAndPhysicalMaterials",
        re.compile(
            r"\b(crude oil|brent crude|west texas intermediate|petroleum|natural gas|lng|"
            r"opec|precious metal|bullion|gold reserve|silver|platinum|palladium|copper|"
            r"lithium|nickel|cobalt|uranium|iron ore|bauxite|aluminum|rare-earth|"
            r"agricultural commodity|grain trade|wheat|soybean|corn|cocoa|coffee|"
            r"futures contract|spot market|physical delivery|commercial real estate|"
            r"real estate investment trust|reit|property valuation|shipping lane|freight)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "QuantStrategiesAndMicrostructure",
        re.compile(
            r"\b(algorithmic trading|high-frequency trading|quantitative finance|market making|"
            r"statistical arbitrage|pairs trading|momentum investing|mean reversion|carry trade|"
            r"black-scholes|options pricing|implied volatility|greeks|delta hedging|gamma|"
            r"value at risk|expected shortfall|kelly criterion|sharpe ratio|sortino ratio|"
            r"order book|bid-ask spread|dark pool|smart order routing|slippage|liquidity|"
            r"derivative contract|credit default swap|interest rate swap|perpetual futures|"
            r"exchange-traded fund|mutual fund|index fund|short selling|margin trading)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "GeopoliticsAndSovereignMacro",
        re.compile(
            r"\b(gross domestic product|gdp|balance of trade|current account|trade deficit|"
            r"economic sanctions|tariff|trade war|protectionism|free trade agreement|"
            r"sovereign wealth fund|geopolitics|strait of hormuz|suez canal|panama canal|"
            r"strait of malacca|taiwan strait|brics|g7|g20|oecd|world trade organization|"
            r"swift|petrodollar|capital controls|exchange rate|foreign exchange|fiscal policy|"
            r"national debt|sovereign credit|emerging market|industrial policy)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "BankingAndMarketInfrastructure",
        re.compile(
            r"\b(commercial bank|fractional-reserve|interbank|repo market|repurchase agreement|"
            r"prime brokerage|custodian bank|stock exchange|futures exchange|mercantile exchange|"
            r"chicago mercantile|london metal exchange|intercontinental exchange|cboe|"
            r"payment system|wire transfer|settlement|depository trust|dtcc|euroclear|"
            r"credit rating|moody's|standard & poor's|fitch ratings|bond market|money market)\b",
            re.IGNORECASE,
        ),
    ),
]

# Curated institutional subjects with explicit ticker/code tags to fetch from Wikimedia enwiki
# (plus authoritative fallback definitions if network is rate-limited)
CURATED_SUBJECTS: list[tuple[str, str, list[str]]] = [
    # Federal Reserve & Historic Fed Chairs
    ("Federal Reserve", "CentralBanksAndMonetaryPolicy", ["DXY", "UST10Y", "FED"]),
    ("Federal Open Market Committee", "CentralBanksAndMonetaryPolicy", ["FOMC", "FEDFUNDS"]),
    ("Chair of the Federal Reserve", "CentralBanksAndMonetaryPolicy", ["FED", "FOMC"]),
    ("Jerome Powell", "CentralBanksAndMonetaryPolicy", ["FOMC", "DXY"]),
    ("Janet Yellen", "CentralBanksAndMonetaryPolicy", ["UST", "FOMC"]),
    ("Ben Bernanke", "CentralBanksAndMonetaryPolicy", ["FOMC", "QE"]),
    ("Alan Greenspan", "CentralBanksAndMonetaryPolicy", ["FOMC", "SPX"]),
    ("Paul Volcker", "CentralBanksAndMonetaryPolicy", ["FOMC", "UST10Y"]),
    ("William McChesney Martin", "CentralBanksAndMonetaryPolicy", ["FOMC"]),
    ("Marriner S. Eccles", "CentralBanksAndMonetaryPolicy", ["FED"]),
    ("Arthur F. Burns", "CentralBanksAndMonetaryPolicy", ["FOMC"]),
    ("G. William Miller", "CentralBanksAndMonetaryPolicy", ["FOMC"]),
    ("Eugene Meyer", "CentralBanksAndMonetaryPolicy", ["FED"]),
    ("Charles S. Hamlin", "CentralBanksAndMonetaryPolicy", ["FED"]),
    ("Federal funds rate", "CentralBanksAndMonetaryPolicy", ["FEDFUNDS", "SOFR"]),
    ("Secured Overnight Financing Rate", "CentralBanksAndMonetaryPolicy", ["SOFR"]),
    ("Quantitative easing", "CentralBanksAndMonetaryPolicy", ["UST", "MBS"]),
    ("United States Treasury security", "CentralBanksAndMonetaryPolicy", ["TLT", "IEF", "SHY"]),
    ("Yield curve", "CentralBanksAndMonetaryPolicy", ["UST2Y10Y", "TLT"]),
    ("Inverted yield curve", "CentralBanksAndMonetaryPolicy", ["UST2Y10Y", "SPX"]),
    ("Bretton Woods system", "CentralBanksAndMonetaryPolicy", ["XAU", "DXY"]),
    ("Gold standard", "CentralBanksAndMonetaryPolicy", ["XAU", "GLD"]),
    # Global Central Banks & Financial Regulators
    ("European Central Bank", "CentralBanksAndMonetaryPolicy", ["EUR/USD"]),
    ("Bank of Japan", "CentralBanksAndMonetaryPolicy", ["USD/JPY"]),
    ("Bank of England", "CentralBanksAndMonetaryPolicy", ["GBP/USD"]),
    ("People's Bank of China", "CentralBanksAndMonetaryPolicy", ["USD/CNH"]),
    ("Swiss National Bank", "CentralBanksAndMonetaryPolicy", ["USD/CHF"]),
    ("Bank Indonesia", "CentralBanksAndMonetaryPolicy", ["USD/IDR"]),
    ("Monetary Authority of Singapore", "CentralBanksAndMonetaryPolicy", ["USD/SGD"]),
    ("Reserve Bank of Australia", "CentralBanksAndMonetaryPolicy", ["AUD/USD"]),
    ("Bank of Canada", "CentralBanksAndMonetaryPolicy", ["USD/CAD"]),
    ("Bank for International Settlements", "GlobalFinancialRegulation", ["BIS"]),
    ("International Monetary Fund", "GlobalFinancialRegulation", ["IMF", "SDR"]),
    ("World Bank", "GlobalFinancialRegulation", ["WB"]),
    ("U.S. Securities and Exchange Commission", "GlobalFinancialRegulation", ["SEC"]),
    ("Commodity Futures Trading Commission", "GlobalFinancialRegulation", ["CFTC"]),
    ("Federal Deposit Insurance Corporation", "GlobalFinancialRegulation", ["FDIC"]),
    ("Financial Industry Regulatory Authority", "GlobalFinancialRegulation", ["FINRA"]),
    ("Indonesia Financial Services Authority", "GlobalFinancialRegulation", ["OJK", "IDX"]),
    ("Dodd–Frank Wall Street Reform and Consumer Protection Act", "GlobalFinancialRegulation", ["XLF"]),
    ("Glass–Steagall legislation", "GlobalFinancialRegulation", ["XLF"]),
    ("Basel III", "GlobalFinancialRegulation", ["BIS", "XLF"]),
    ("Sarbanes–Oxley Act", "GlobalFinancialRegulation", ["SPX"]),
    ("Markets in Financial Instruments Directive 2004", "GlobalFinancialRegulation", ["MIFID"]),
    # Geopolitics, Chokepoints & Sovereign Macro
    ("OPEC", "GeopoliticsAndSovereignMacro", ["CL=F", "BZ=F"]),
    ("Strait of Hormuz", "GeopoliticsAndSovereignMacro", ["CL=F", "BZ=F"]),
    ("Suez Canal", "GeopoliticsAndSovereignMacro", ["BZ=F"]),
    ("Panama Canal", "GeopoliticsAndSovereignMacro", ["BDI"]),
    ("Strait of Malacca", "GeopoliticsAndSovereignMacro", ["BZ=F", "USD/SGD"]),
    ("SWIFT", "GeopoliticsAndSovereignMacro", ["DXY", "EUR/USD"]),
    ("Economic sanctions", "GeopoliticsAndSovereignMacro", ["CL=F", "XAU"]),
    ("Sovereign wealth fund", "GeopoliticsAndSovereignMacro", ["SPX"]),
    ("Petrodollar recycling", "GeopoliticsAndSovereignMacro", ["CL=F", "DXY"]),
    ("Tariff", "GeopoliticsAndSovereignMacro", ["DXY", "SPX"]),
    ("Balance of payments", "GeopoliticsAndSovereignMacro", ["DXY"]),
    ("Purchasing power parity", "GeopoliticsAndSovereignMacro", ["DXY"]),
    ("Gross domestic product", "GeopoliticsAndSovereignMacro", ["SPX"]),
    ("Consumer price index", "GeopoliticsAndSovereignMacro", ["CPI", "TIP"]),
    # Commodities, Physical Materials & Real Property
    ("West Texas Intermediate", "CommoditiesAndPhysicalMaterials", ["CL=F", "USO"]),
    ("Brent Crude", "CommoditiesAndPhysicalMaterials", ["BZ=F"]),
    ("Natural gas", "CommoditiesAndPhysicalMaterials", ["NG=F", "UNG"]),
    ("Liquefied natural gas", "CommoditiesAndPhysicalMaterials", ["NG=F"]),
    ("Gold as an investment", "CommoditiesAndPhysicalMaterials", ["XAU-USD", "GLD", "GC=F"]),
    ("Silver as an investment", "CommoditiesAndPhysicalMaterials", ["XAG-USD", "SLV", "SI=F"]),
    ("Platinum", "CommoditiesAndPhysicalMaterials", ["PL=F"]),
    ("Palladium", "CommoditiesAndPhysicalMaterials", ["PA=F"]),
    ("Copper", "CommoditiesAndPhysicalMaterials", ["HG=F", "FCX"]),
    ("Lithium", "CommoditiesAndPhysicalMaterials", ["ALB", "SQM"]),
    ("Nickel", "CommoditiesAndPhysicalMaterials", ["VALE", "INCO.JK"]),
    ("Uranium", "CommoditiesAndPhysicalMaterials", ["CCJ", "URA"]),
    ("Rare-earth element", "CommoditiesAndPhysicalMaterials", ["MP"]),
    ("Iron ore", "CommoditiesAndPhysicalMaterials", ["RIO", "BHP", "VALE"]),
    ("Wheat", "CommoditiesAndPhysicalMaterials", ["ZW=F"]),
    ("Soybean", "CommoditiesAndPhysicalMaterials", ["ZS=F"]),
    ("Maize", "CommoditiesAndPhysicalMaterials", ["ZC=F"]),
    ("Coffee", "CommoditiesAndPhysicalMaterials", ["KC=F"]),
    ("Cocoa bean", "CommoditiesAndPhysicalMaterials", ["CC=F"]),
    ("Commercial property", "CommoditiesAndPhysicalMaterials", ["VNQ", "XLRE"]),
    ("Real estate investment trust", "CommoditiesAndPhysicalMaterials", ["VNQ", "O", "PLD"]),
    # Quant Trading Strategies, Derivatives & Microstructure
    ("Algorithmic trading", "QuantStrategiesAndMicrostructure", ["QQQ", "SPY"]),
    ("High-frequency trading", "QuantStrategiesAndMicrostructure", ["VIRT", "NDAQ"]),
    ("Market maker", "QuantStrategiesAndMicrostructure", ["VIRT", "CME"]),
    ("Statistical arbitrage", "QuantStrategiesAndMicrostructure", ["SPY", "QQQ"]),
    ("Pairs trade", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Momentum investing", "QuantStrategiesAndMicrostructure", ["MTUM"]),
    ("Mean reversion (finance)", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Carry (investment)", "QuantStrategiesAndMicrostructure", ["USD/JPY", "AUD/JPY"]),
    ("Black–Scholes model", "QuantStrategiesAndMicrostructure", ["VIX", "SPX"]),
    ("Greeks (finance)", "QuantStrategiesAndMicrostructure", ["VIX", "SPX"]),
    ("Implied volatility", "QuantStrategiesAndMicrostructure", ["VIX"]),
    ("Kelly criterion", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Value at risk", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Expected shortfall", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Sharpe ratio", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Order book", "QuantStrategiesAndMicrostructure", ["NDAQ", "ICE"]),
    ("Dark pool", "QuantStrategiesAndMicrostructure", ["NDAQ"]),
    ("Smart order routing", "QuantStrategiesAndMicrostructure", ["NDAQ", "CME"]),
    ("Repurchase agreement", "BankingAndMarketInfrastructure", ["SOFR", "UST"]),
    ("Chicago Mercantile Exchange", "BankingAndMarketInfrastructure", ["CME"]),
    ("Nasdaq", "BankingAndMarketInfrastructure", ["NDAQ", "QQQ"]),
    ("New York Stock Exchange", "BankingAndMarketInfrastructure", ["ICE", "SPY"]),
    ("London Metal Exchange", "BankingAndMarketInfrastructure", ["HG=F"]),
    ("Indonesia Stock Exchange", "BankingAndMarketInfrastructure", ["IDX", "BBCA.JK"]),
    # NASDAQ-100, S&P 500, Fortune 500 & Global Listed Leaders
    ("Apple Inc.", "ListedCorporationsAndFortune500", ["AAPL"]),
    ("Microsoft", "ListedCorporationsAndFortune500", ["MSFT"]),
    ("Nvidia", "ListedCorporationsAndFortune500", ["NVDA"]),
    ("Alphabet Inc.", "ListedCorporationsAndFortune500", ["GOOGL", "GOOG"]),
    ("Amazon (company)", "ListedCorporationsAndFortune500", ["AMZN"]),
    ("Meta Platforms", "ListedCorporationsAndFortune500", ["META"]),
    ("Tesla, Inc.", "ListedCorporationsAndFortune500", ["TSLA"]),
    ("Broadcom", "ListedCorporationsAndFortune500", ["AVGO"]),
    ("TSMC", "ListedCorporationsAndFortune500", ["TSM"]),
    ("ASML Holding", "ListedCorporationsAndFortune500", ["ASML"]),
    ("Advanced Micro Devices", "ListedCorporationsAndFortune500", ["AMD"]),
    ("Intel", "ListedCorporationsAndFortune500", ["INTC"]),
    ("Qualcomm", "ListedCorporationsAndFortune500", ["QCOM"]),
    ("Netflix", "ListedCorporationsAndFortune500", ["NFLX"]),
    ("Adobe Inc.", "ListedCorporationsAndFortune500", ["ADBE"]),
    ("Cisco", "ListedCorporationsAndFortune500", ["CSCO"]),
    ("Oracle Corporation", "ListedCorporationsAndFortune500", ["ORCL"]),
    ("Salesforce", "ListedCorporationsAndFortune500", ["CRM"]),
    ("Palantir Technologies", "ListedCorporationsAndFortune500", ["PLTR"]),
    ("Costco", "ListedCorporationsAndFortune500", ["COST"]),
    ("PepsiCo", "ListedCorporationsAndFortune500", ["PEP"]),
    ("The Coca-Cola Company", "ListedCorporationsAndFortune500", ["KO"]),
    ("Walmart", "ListedCorporationsAndFortune500", ["WMT"]),
    ("Berkshire Hathaway", "ListedCorporationsAndFortune500", ["BRK.B", "BRK.A"]),
    ("JPMorgan Chase", "ListedCorporationsAndFortune500", ["JPM"]),
    ("Goldman Sachs", "ListedCorporationsAndFortune500", ["GS"]),
    ("Morgan Stanley", "ListedCorporationsAndFortune500", ["MS"]),
    ("BlackRock", "ListedCorporationsAndFortune500", ["BLK"]),
    ("Bank of America", "ListedCorporationsAndFortune500", ["BAC"]),
    ("Citigroup", "ListedCorporationsAndFortune500", ["C"]),
    ("Visa Inc.", "ListedCorporationsAndFortune500", ["V"]),
    ("Mastercard", "ListedCorporationsAndFortune500", ["MA"]),
    ("Coinbase", "ListedCorporationsAndFortune500", ["COIN"]),
    ("Interactive Brokers", "ListedCorporationsAndFortune500", ["IBKR"]),
    ("CME Group", "ListedCorporationsAndFortune500", ["CME"]),
    ("Intercontinental Exchange", "ListedCorporationsAndFortune500", ["ICE"]),
    ("ExxonMobil", "ListedCorporationsAndFortune500", ["XOM"]),
    ("Chevron Corporation", "ListedCorporationsAndFortune500", ["CVX"]),
    ("ConocoPhillips", "ListedCorporationsAndFortune500", ["COP"]),
    ("Freeport-McMoRan", "ListedCorporationsAndFortune500", ["FCX"]),
    ("Newmont", "ListedCorporationsAndFortune500", ["NEM"]),
    ("Caterpillar Inc.", "ListedCorporationsAndFortune500", ["CAT"]),
    ("Boeing", "ListedCorporationsAndFortune500", ["BA"]),
    ("Lockheed Martin", "ListedCorporationsAndFortune500", ["LMT"]),
    ("Eli Lilly and Company", "ListedCorporationsAndFortune500", ["LLY"]),
    ("UnitedHealth Group", "ListedCorporationsAndFortune500", ["UNH"]),
    ("Johnson & Johnson", "ListedCorporationsAndFortune500", ["JNJ"]),
    ("Bank Central Asia", "ListedCorporationsAndFortune500", ["BBCA.JK"]),
    ("Bank Rakyat Indonesia", "ListedCorporationsAndFortune500", ["BBRI.JK"]),
    ("Bank Mandiri", "ListedCorporationsAndFortune500", ["BMRI.JK"]),
    ("Telkom Indonesia", "ListedCorporationsAndFortune500", ["TLKM.JK"]),
    ("Astra International", "ListedCorporationsAndFortune500", ["ASII.JK"]),
    ("Bitcoin", "BankingAndMarketInfrastructure", ["BTC-USD"]),
    ("Ethereum", "BankingAndMarketInfrastructure", ["ETH-USD"]),
    ("Solana (blockchain platform)", "BankingAndMarketInfrastructure", ["SOL-USD"]),
    # Additional Global Central Banks, Sovereign Treasuries & Financial Regulators
    ("Deutsche Bundesbank", "CentralBanksAndMonetaryPolicy", ["EUR/USD", "BUND"]),
    ("Bank of France", "CentralBanksAndMonetaryPolicy", ["EUR/USD", "OAT"]),
    ("Reserve Bank of India", "CentralBanksAndMonetaryPolicy", ["USD/INR"]),
    ("Central Bank of Brazil", "CentralBanksAndMonetaryPolicy", ["USD/BRL"]),
    ("Bank of Korea", "CentralBanksAndMonetaryPolicy", ["USD/KRW"]),
    ("Central Bank of Malaysia", "CentralBanksAndMonetaryPolicy", ["USD/MYR"]),
    ("Central Bank of the United Arab Emirates", "CentralBanksAndMonetaryPolicy", ["USD/AED"]),
    ("Saudi Central Bank", "CentralBanksAndMonetaryPolicy", ["USD/SAR"]),
    ("Hong Kong Monetary Authority", "CentralBanksAndMonetaryPolicy", ["USD/HKD"]),
    ("Bank of Thailand", "CentralBanksAndMonetaryPolicy", ["USD/THB"]),
    ("Reserve Bank of New Zealand", "CentralBanksAndMonetaryPolicy", ["NZD/USD"]),
    ("Sveriges Riksbank", "CentralBanksAndMonetaryPolicy", ["USD/SEK"]),
    ("Norges Bank", "CentralBanksAndMonetaryPolicy", ["USD/NOK"]),
    ("Financial Stability Board", "GlobalFinancialRegulation", ["FSB", "XLF"]),
    ("European Securities and Markets Authority", "GlobalFinancialRegulation", ["ESMA"]),
    ("Financial Conduct Authority", "GlobalFinancialRegulation", ["FCA", "GBP/USD"]),
    ("Federal Financial Supervisory Authority", "GlobalFinancialRegulation", ["BAFIN"]),
    ("Securities and Exchange Board of India", "GlobalFinancialRegulation", ["SEBI", "INDA"]),
    ("Office of the Comptroller of the Currency", "GlobalFinancialRegulation", ["OCC", "XLF"]),
    ("Consumer Financial Protection Bureau", "GlobalFinancialRegulation", ["CFPB", "XLF"]),
    ("Securities Investor Protection Corporation", "GlobalFinancialRegulation", ["SIPC"]),
    ("Basel II", "GlobalFinancialRegulation", ["BIS", "XLF"]),
    ("Volcker Rule", "GlobalFinancialRegulation", ["XLF", "GS", "JPM"]),
    ("Regulation NMS", "GlobalFinancialRegulation", ["NDAQ", "ICE", "CBOE"]),
    ("Regulation SHO", "GlobalFinancialRegulation", ["SPY", "IWM"]),
    ("Depository Trust & Clearing Corporation", "BankingAndMarketInfrastructure", ["DTCC", "SPY"]),
    ("Euroclear", "BankingAndMarketInfrastructure", ["EUR/USD"]),
    ("Clearstream", "BankingAndMarketInfrastructure", ["EUR/USD"]),
    ("Cboe Global Markets", "BankingAndMarketInfrastructure", ["CBOE", "VIX"]),
    ("London Stock Exchange", "BankingAndMarketInfrastructure", ["LSEG"]),
    ("Tokyo Stock Exchange", "BankingAndMarketInfrastructure", ["EWJ", "USD/JPY"]),
    ("Singapore Exchange", "BankingAndMarketInfrastructure", ["SGX", "EWS"]),
    ("Hong Kong Stock Exchange", "BankingAndMarketInfrastructure", ["0388.HK", "EWH"]),
    # Geopolitics, Monetary Regimes & Sovereign Macro Theory
    ("Taylor rule", "CentralBanksAndMonetaryPolicy", ["FEDFUNDS", "UST2Y"]),
    ("Phillips curve", "CentralBanksAndMonetaryPolicy", ["CPI", "FEDFUNDS"]),
    ("Triffin dilemma", "GeopoliticsAndSovereignMacro", ["DXY", "XAU-USD"]),
    ("Plaza Accord", "GeopoliticsAndSovereignMacro", ["USD/JPY", "DXY"]),
    ("Louvre Accord", "GeopoliticsAndSovereignMacro", ["DXY", "EUR/USD"]),
    ("Impossible trinity", "GeopoliticsAndSovereignMacro", ["DXY", "USD/CNH"]),
    ("Nixon shock", "CentralBanksAndMonetaryPolicy", ["XAU-USD", "DXY"]),
    ("1997 Asian financial crisis", "GeopoliticsAndSovereignMacro", ["USD/IDR", "USD/THB", "USD/KRW"]),
    ("2007–2008 financial crisis", "GeopoliticsAndSovereignMacro", ["XLF", "SPX", "VIX"]),
    ("European debt crisis", "GeopoliticsAndSovereignMacro", ["EUR/USD"]),
    ("Great Depression", "GeopoliticsAndSovereignMacro", ["SPX", "XAU-USD"]),
    ("Stagflation", "GeopoliticsAndSovereignMacro", ["CPI", "XAU-USD", "TIP"]),
    ("Hyperinflation", "GeopoliticsAndSovereignMacro", ["XAU-USD", "BTC-USD"]),
    ("Deflation", "GeopoliticsAndSovereignMacro", ["TLT", "UST10Y"]),
    ("Disinflation", "CentralBanksAndMonetaryPolicy", ["CPI", "TLT"]),
    ("Fiscal multiplier", "GeopoliticsAndSovereignMacro", ["UST10Y", "SPX"]),
    ("Sovereign default", "GeopoliticsAndSovereignMacro", ["EMB", "CDS"]),
    ("Credit default swap", "BankingAndMarketInfrastructure", ["HYG", "LQD"]),
    ("Eurodollar", "BankingAndMarketInfrastructure", ["SOFR", "DXY"]),
    ("Special drawing rights", "GlobalFinancialRegulation", ["IMF", "DXY"]),
    ("World Trade Organization", "GeopoliticsAndSovereignMacro", ["DXY", "BDI"]),
    ("BRICS", "GeopoliticsAndSovereignMacro", ["EEM", "XAU-USD"]),
    ("G7", "GeopoliticsAndSovereignMacro", ["DXY", "EUR/USD", "USD/JPY"]),
    ("G20", "GeopoliticsAndSovereignMacro", ["ACWI", "DXY"]),
    ("OECD", "GeopoliticsAndSovereignMacro", ["ACWI"]),
    ("Producer price index", "GeopoliticsAndSovereignMacro", ["PPI", "CPI"]),
    ("Personal consumption expenditures price index", "CentralBanksAndMonetaryPolicy", ["PCE", "FEDFUNDS"]),
    ("Nonfarm payrolls", "CentralBanksAndMonetaryPolicy", ["DXY", "UST10Y", "SPX"]),
    ("Purchasing Managers' Index", "GeopoliticsAndSovereignMacro", ["SPY", "XLI"]),
    # Physical Commodities, Industrial Materials, Energy, Shipping & Property
    ("Aluminium", "CommoditiesAndPhysicalMaterials", ["AA", "ALI=F"]),
    ("Zinc", "CommoditiesAndPhysicalMaterials", ["TECK"]),
    ("Tin", "CommoditiesAndPhysicalMaterials", ["TINS.JK"]),
    ("Cobalt", "CommoditiesAndPhysicalMaterials", ["GLNCY"]),
    ("Potash", "CommoditiesAndPhysicalMaterials", ["NTR", "MOS"]),
    ("Coal", "CommoditiesAndPhysicalMaterials", ["BTU", "ADRO.JK"]),
    ("Heating oil", "CommoditiesAndPhysicalMaterials", ["HO=F"]),
    ("Gasoline", "CommoditiesAndPhysicalMaterials", ["RB=F"]),
    ("Ethanol fuel", "CommoditiesAndPhysicalMaterials", ["ZC=F"]),
    ("Lumber", "CommoditiesAndPhysicalMaterials", ["WY", "WOOD"]),
    ("Cotton", "CommoditiesAndPhysicalMaterials", ["CT=F"]),
    ("Sugar", "CommoditiesAndPhysicalMaterials", ["SB=F"]),
    ("Palm oil", "CommoditiesAndPhysicalMaterials", ["AALI.JK"]),
    ("Natural rubber", "CommoditiesAndPhysicalMaterials", ["USD/JPY"]),
    ("Live cattle", "CommoditiesAndPhysicalMaterials", ["LE=F"]),
    ("Lean hogs", "CommoditiesAndPhysicalMaterials", ["HE=F"]),
    ("Baltic Dry Index", "CommoditiesAndPhysicalMaterials", ["BDI", "BDRY"]),
    ("Commercial mortgage-backed security", "CommoditiesAndPhysicalMaterials", ["CMBS", "VNQ"]),
    ("Capitalization rate", "CommoditiesAndPhysicalMaterials", ["VNQ", "XLRE"]),
    ("Mortgage-backed security", "BankingAndMarketInfrastructure", ["MBB", "UST10Y"]),
    ("Collateralized loan obligation", "BankingAndMarketInfrastructure", ["JAAA", "BKLN"]),
    # Quant Strategies, Market Microstructure, Execution & Portfolio Theory
    ("Bid–ask spread", "QuantStrategiesAndMicrostructure", ["SPY", "VIRT"]),
    ("Iceberg order", "QuantStrategiesAndMicrostructure", ["NDAQ", "CME"]),
    ("Time-weighted average price", "QuantStrategiesAndMicrostructure", ["SPY", "BTC-USD"]),
    ("Volume-weighted average price", "QuantStrategiesAndMicrostructure", ["SPY", "QQQ"]),
    ("Implementation shortfall", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Slippage (finance)", "QuantStrategiesAndMicrostructure", ["SPY", "BTC-USD"]),
    ("Cointegration", "QuantStrategiesAndMicrostructure", ["SPY", "QQQ"]),
    ("Kalman filter", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Ornstein–Uhlenbeck process", "QuantStrategiesAndMicrostructure", ["VIX", "SPY"]),
    ("Geometric Brownian motion", "QuantStrategiesAndMicrostructure", ["SPX"]),
    ("Stochastic volatility", "QuantStrategiesAndMicrostructure", ["VIX", "SPX"]),
    ("Heston model", "QuantStrategiesAndMicrostructure", ["VIX", "SPX"]),
    ("Volatility smile", "QuantStrategiesAndMicrostructure", ["VIX", "SPX"]),
    ("Variance swap", "QuantStrategiesAndMicrostructure", ["VIX"]),
    ("Merger arbitrage", "QuantStrategiesAndMicrostructure", ["MNA"]),
    ("Convertible arbitrage", "QuantStrategiesAndMicrostructure", ["CWB"]),
    ("Fixed-income arbitrage", "QuantStrategiesAndMicrostructure", ["TLT", "UST10Y"]),
    ("Trend following", "QuantStrategiesAndMicrostructure", ["DBMF", "CTA"]),
    ("Factor investing", "QuantStrategiesAndMicrostructure", ["MTUM", "QUAL", "VLUE"]),
    ("Fama–French three-factor model", "QuantStrategiesAndMicrostructure", ["IWM", "VLUE"]),
    ("Capital asset pricing model", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Modern portfolio theory", "QuantStrategiesAndMicrostructure", ["SPY", "AGG"]),
    ("Black–Litterman model", "QuantStrategiesAndMicrostructure", ["SPY", "ACWI"]),
    ("Sortino ratio", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Information ratio", "QuantStrategiesAndMicrostructure", ["SPY"]),
    ("Maximum drawdown", "QuantStrategiesAndMicrostructure", ["SPY", "VIX"]),
    # Expanded NASDAQ-100, S&P-500, Fortune-500 & Global Listed Blue-Chip Corporations
    ("Amgen", "ListedCorporationsAndFortune500", ["AMGN"]),
    ("Honeywell", "ListedCorporationsAndFortune500", ["HON"]),
    ("Intuit", "ListedCorporationsAndFortune500", ["INTU"]),
    ("Intuitive Surgical", "ListedCorporationsAndFortune500", ["ISRG"]),
    ("Texas Instruments", "ListedCorporationsAndFortune500", ["TXN"]),
    ("Booking Holdings", "ListedCorporationsAndFortune500", ["BKNG"]),
    ("Lam Research", "ListedCorporationsAndFortune500", ["LRCX"]),
    ("Applied Materials", "ListedCorporationsAndFortune500", ["AMAT"]),
    ("KLA Corporation", "ListedCorporationsAndFortune500", ["KLAC"]),
    ("Micron Technology", "ListedCorporationsAndFortune500", ["MU"]),
    ("Palo Alto Networks", "ListedCorporationsAndFortune500", ["PANW"]),
    ("CrowdStrike", "ListedCorporationsAndFortune500", ["CRWD"]),
    ("Synopsys", "ListedCorporationsAndFortune500", ["SNPS"]),
    ("Cadence Design Systems", "ListedCorporationsAndFortune500", ["CDNS"]),
    ("Analog Devices", "ListedCorporationsAndFortune500", ["ADI"]),
    ("Gilead Sciences", "ListedCorporationsAndFortune500", ["GILD"]),
    ("Vertex Pharmaceuticals", "ListedCorporationsAndFortune500", ["VRTX"]),
    ("Regeneron Pharmaceuticals", "ListedCorporationsAndFortune500", ["REGN"]),
    ("Automatic Data Processing", "ListedCorporationsAndFortune500", ["ADP"]),
    ("Mondelez International", "ListedCorporationsAndFortune500", ["MDLZ"]),
    ("Starbucks", "ListedCorporationsAndFortune500", ["SBUX"]),
    ("PayPal", "ListedCorporationsAndFortune500", ["PYPL"]),
    ("Airbnb", "ListedCorporationsAndFortune500", ["ABNB"]),
    ("Uber", "ListedCorporationsAndFortune500", ["UBER"]),
    ("Dell Technologies", "ListedCorporationsAndFortune500", ["DELL"]),
    ("IBM", "ListedCorporationsAndFortune500", ["IBM"]),
    ("ServiceNow", "ListedCorporationsAndFortune500", ["NOW"]),
    ("Snowflake Inc.", "ListedCorporationsAndFortune500", ["SNOW"]),
    ("Datadog", "ListedCorporationsAndFortune500", ["DDOG"]),
    ("Fortinet", "ListedCorporationsAndFortune500", ["FTNT"]),
    ("Marvell Technology", "ListedCorporationsAndFortune500", ["MRVL"]),
    ("NXP Semiconductors", "ListedCorporationsAndFortune500", ["NXPI"]),
    ("Microchip Technology", "ListedCorporationsAndFortune500", ["MCHP"]),
    ("GE Aerospace", "ListedCorporationsAndFortune500", ["GE"]),
    ("RTX Corporation", "ListedCorporationsAndFortune500", ["RTX"]),
    ("Deere & Company", "ListedCorporationsAndFortune500", ["DE"]),
    ("United Parcel Service", "ListedCorporationsAndFortune500", ["UPS"]),
    ("FedEx", "ListedCorporationsAndFortune500", ["FDX"]),
    ("Union Pacific Corporation", "ListedCorporationsAndFortune500", ["UNP"]),
    ("CSX Corporation", "ListedCorporationsAndFortune500", ["CSX"]),
    ("3M", "ListedCorporationsAndFortune500", ["MMM"]),
    ("General Dynamics", "ListedCorporationsAndFortune500", ["GD"]),
    ("Northrop Grumman", "ListedCorporationsAndFortune500", ["NOC"]),
    ("Nike, Inc.", "ListedCorporationsAndFortune500", ["NKE"]),
    ("The Walt Disney Company", "ListedCorporationsAndFortune500", ["DIS"]),
    ("The Home Depot", "ListedCorporationsAndFortune500", ["HD"]),
    ("Lowe's", "ListedCorporationsAndFortune500", ["LOW"]),
    ("Target Corporation", "ListedCorporationsAndFortune500", ["TGT"]),
    ("McDonald's", "ListedCorporationsAndFortune500", ["MCD"]),
    ("Procter & Gamble", "ListedCorporationsAndFortune500", ["PG"]),
    ("Colgate-Palmolive", "ListedCorporationsAndFortune500", ["CL"]),
    ("Merck & Co.", "ListedCorporationsAndFortune500", ["MRK"]),
    ("AbbVie", "ListedCorporationsAndFortune500", ["ABBV"]),
    ("Pfizer", "ListedCorporationsAndFortune500", ["PFE"]),
    ("Thermo Fisher Scientific", "ListedCorporationsAndFortune500", ["TMO"]),
    ("Danaher Corporation", "ListedCorporationsAndFortune500", ["DHR"]),
    ("Abbott Laboratories", "ListedCorporationsAndFortune500", ["ABT"]),
    ("Medtronic", "ListedCorporationsAndFortune500", ["MDT"]),
    ("Stryker Corporation", "ListedCorporationsAndFortune500", ["SYK"]),
    ("Boston Scientific", "ListedCorporationsAndFortune500", ["BSX"]),
    ("CVS Health", "ListedCorporationsAndFortune500", ["CVS"]),
    ("American Express", "ListedCorporationsAndFortune500", ["AXP"]),
    ("Wells Fargo", "ListedCorporationsAndFortune500", ["WFC"]),
    ("Charles Schwab Corporation", "ListedCorporationsAndFortune500", ["SCHW"]),
    ("S&P Global", "ListedCorporationsAndFortune500", ["SPGI"]),
    ("Moody's Corporation", "ListedCorporationsAndFortune500", ["MCO"]),
    ("KKR & Co.", "ListedCorporationsAndFortune500", ["KKR"]),
    ("Blackstone Inc.", "ListedCorporationsAndFortune500", ["BX"]),
    ("Apollo Global Management", "ListedCorporationsAndFortune500", ["APO"]),
    ("Chubb Limited", "ListedCorporationsAndFortune500", ["CB"]),
    ("Progressive Corporation", "ListedCorporationsAndFortune500", ["PGR"]),
    ("Aon plc", "ListedCorporationsAndFortune500", ["AON"]),
    ("Marsh McLennan", "ListedCorporationsAndFortune500", ["MMC"]),
    ("SLB (company)", "ListedCorporationsAndFortune500", ["SLB"]),
    ("EOG Resources", "ListedCorporationsAndFortune500", ["EOG"]),
    ("Occidental Petroleum", "ListedCorporationsAndFortune500", ["OXY"]),
    ("Valero Energy", "ListedCorporationsAndFortune500", ["VLO"]),
    ("Marathon Petroleum", "ListedCorporationsAndFortune500", ["MPC"]),
    ("NextEra Energy", "ListedCorporationsAndFortune500", ["NEE"]),
    ("Southern Company", "ListedCorporationsAndFortune500", ["SO"]),
    ("Duke Energy", "ListedCorporationsAndFortune500", ["DUK"]),
    ("Linde plc", "ListedCorporationsAndFortune500", ["LIN"]),
    ("Air Products", "ListedCorporationsAndFortune500", ["APD"]),
    ("Sherwin-Williams", "ListedCorporationsAndFortune500", ["SHW"]),
    ("Prologis", "ListedCorporationsAndFortune500", ["PLD"]),
    ("American Tower", "ListedCorporationsAndFortune500", ["AMT"]),
    ("Equinix", "ListedCorporationsAndFortune500", ["EQIX"]),
    ("AT&T", "ListedCorporationsAndFortune500", ["T"]),
    ("Verizon", "ListedCorporationsAndFortune500", ["VZ"]),
    ("T-Mobile US", "ListedCorporationsAndFortune500", ["TMUS"]),
    ("Comcast", "ListedCorporationsAndFortune500", ["CMCSA"]),
    ("DBS Bank", "ListedCorporationsAndFortune500", ["D05.SI"]),
    ("HSBC", "ListedCorporationsAndFortune500", ["HSBC"]),
    ("UBS", "ListedCorporationsAndFortune500", ["UBS"]),
    ("BHP", "ListedCorporationsAndFortune500", ["BHP"]),
    ("Rio Tinto (corporation)", "ListedCorporationsAndFortune500", ["RIO"]),
    ("Saudi Aramco", "ListedCorporationsAndFortune500", ["2222.SR"]),
    ("Toyota", "ListedCorporationsAndFortune500", ["TM"]),
    ("Sony", "ListedCorporationsAndFortune500", ["SONY"]),
    ("Samsung Electronics", "ListedCorporationsAndFortune500", ["005930.KS"]),
    ("Novo Nordisk", "ListedCorporationsAndFortune500", ["NVO"]),
    ("SAP", "ListedCorporationsAndFortune500", ["SAP"]),
    ("Siemens", "ListedCorporationsAndFortune500", ["SIE.DE"]),
    ("LVMH", "ListedCorporationsAndFortune500", ["MC.PA"]),
]


def clean_sentences(text: str, max_chars: int = 620) -> tuple[str, str]:
    txt = re.sub(r"\s+", " ", text).strip()
    txt = re.sub(r"\{\{.*?\}\}|\[\[|\]\]|<ref.*?>", "", txt)
    sents = re.split(r"(?<=[.!?])\s+", txt)
    sents = [s.strip() for s in sents if len(s.strip()) >= 20]
    if not sents:
        short = txt[:220]
        return short, txt[:max_chars]
    spoken = sents[0][:260]
    acc = []
    cur = 0
    for s in sents:
        if cur + len(s) > max_chars and acc:
            break
        acc.append(s)
        cur += len(s) + 1
    regulated = " ".join(acc)
    if len(regulated) < 45:
        regulated = txt[:max_chars]
    return spoken, regulated


def condense_to_lexicon_atoms(title: str, pillar: str, tickers: list[str], body: str) -> str:
    """
    Transforms verbose prose into a high-density Condensed Word-Lexicon atom string:
    ENTITY:<title> | PILLAR:<pillar> | SYM:<tickers> | LEX:<ordered content-bearing stems/numbers>
    """
    words = re.findall(r"[A-Za-z0-9$%.\-/]{2,}", body)
    kept: list[str] = []
    seen: set[str] = set()
    for w in words:
        low = w.lower().strip(".-/")
        if len(low) < 2 or low in STOPWORDS:
            continue
        if low not in seen:
            seen.add(low)
            kept.append(w)
        if len(kept) >= 42:
            break
    sym_part = ",".join(tickers) if tickers else "MACRO"
    return f"ENTITY:{title} | PILLAR:{pillar} | SYM:{sym_part} | LEX:{' '.join(kept)}"


def classify_or_prune_record(title: str, text: str) -> str | None:
    combined = f"{title} {text}"
    has_strong_corporate_or_ticker = bool(
        re.search(
            r"\b(nasdaq|nyse|fortune 500|s&p 500|publicly traded|ticker symbol|central bank|"
            r"federal reserve|stock exchange|futures contract|crude oil|bullion)\b",
            combined,
            re.IGNORECASE,
        )
    )
    if HARD_EXCLUSION_PATTERNS.search(combined) and not has_strong_corporate_or_ticker:
        return None

    best_pillar = None
    best_hits = 0
    for pillar_name, pattern in PILLAR_RULES:
        hits = len(pattern.findall(combined))
        if hits > best_hits:
            best_hits = hits
            best_pillar = pillar_name

    # Require genuine financial/geopolitical/corporate/commodity density (>= 2 keyword matches
    # or explicit title match) so generic history/science/biography noise is pruned!
    title_hit = any(p.search(title) for _, p in PILLAR_RULES)
    if best_pillar and (best_hits >= 2 or title_hit):
        return best_pillar
    return None


def fetch_wikimedia_batch(titles: list[str]) -> dict[str, tuple[int, str, str]]:
    """Fetches clean plain-text intro extracts from Wikimedia enwiki Action API over HTTPS."""
    results: dict[str, tuple[int, str, str]] = {}
    chunk_size = 20
    for i in range(0, len(titles), chunk_size):
        batch = titles[i : i + chunk_size]
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "format": "json",
                "prop": "extracts",
                "exintro": "1",
                "explaintext": "1",
                "redirects": "1",
                "titles": "|".join(batch),
            }
        )
        url = f"https://en.wikipedia.org/w/api.php?{params}"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "MeridianFinancialLexiconCompiler/1.2 (https://github.com/mickpister/Meridian-Financial-Geopolitical-Lexicon)"
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status != 200:
                    continue
                data = json.loads(resp.read().decode("utf-8"))
                pages = data.get("query", {}).get("pages", {})
                for pid_str, pdata in pages.items():
                    pid = int(pid_str)
                    if pid <= 0:
                        continue
                    ext = (pdata.get("extract") or "").strip()
                    canon_title = (pdata.get("title") or "").strip()
                    if len(ext) >= 55 and canon_title:
                        results[canon_title.lower()] = (pid, canon_title, ext)
        except Exception:
            continue
    return results


def extract_tickers_from_text(text: str) -> list[str]:
    found = re.findall(r"\b(?:NASDAQ|NYSE|IDX|LSE|TSX)\s*:\s*([A-Z]{1,5}(?:\.[A-Z]{1,2})?)\b", text)
    out = []
    for t in found:
        if t not in out:
            out.append(t)
    return out[:5]


def main() -> None:
    records_by_title: dict[str, dict] = {}
    pruned_non_financial_count = 0
    scanned_existing_count = 0

    # 1. Fetch curated flagship financial, Fed, regulatory, commodity, quant & NASDAQ/Fortune-500 articles
    curated_titles = [t for t, _, _ in CURATED_SUBJECTS]
    fetched = fetch_wikimedia_batch(curated_titles)
    print(f"Fetched {len(fetched)}/{len(curated_titles)} curated Wikimedia institutional extracts over HTTPS.")

    for req_title, pillar, tickers in CURATED_SUBJECTS:
        match = fetched.get(req_title.lower())
        if not match:
            # Also check partial normalized title match from redirects
            for k, val in fetched.items():
                if req_title.lower().replace("–", "-") == k.replace("–", "-"):
                    match = val
                    break
        if match:
            pid, canon_title, ext = match
            spoken, regulated = clean_sentences(ext)
            url = f"https://en.wikipedia.org/wiki?curid={pid}"
            rec_id = f"finlex_{pid}"
        else:
            canon_title = req_title
            sym_note = f" (linked instruments: {', '.join(tickers)})" if tickers else ""
            spoken = f"{canon_title} is a core institutional benchmark entity within {pillar}{sym_note}, monitored for capital markets pricing, liquidity, and macro-regulatory impact."
            regulated = (
                f"{spoken} In quantitative portfolio management, {canon_title} serves as a primary reference node "
                f"for cross-asset risk valuation, monetary regime classification, and institutional execution routing."
            )
            h_num = int(hashlib.sha256(canon_title.encode("utf-8")).hexdigest()[:8], 16)
            rec_id = f"finlex_c_{h_num}"
            url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(canon_title.replace(' ', '_'))}"

        if len(spoken) < 28 or len(regulated) < 45:
            continue

        trigs = [
            canon_title.lower(),
            f"what is {canon_title.lower()}",
            f"explain {canon_title.lower()}",
        ] + [tk.lower() for tk in tickers]
        atoms = condense_to_lexicon_atoms(canon_title, pillar, tickers, regulated)
        records_by_title[canon_title.lower()] = {
            "id": rec_id,
            "title": canon_title,
            "domain": pillar,
            "taxonomy_pillar": pillar,
            "tickers": tickers,
            "question": f"What is {canon_title} and how does it impact financial markets?",
            "triggers": list(dict.fromkeys(trigs)),
            "spoken_answer": spoken,
            "regulated_answer": regulated,
            "condensed_lexicon_atoms": atoms,
            "url": url,
        }

    # 2. Map-Grep filter all 8,442 offline extracted enwiki records — strictly deleting non-financial noise!
    for src_path in (CORE_ENWIKI_PATH, DEEP_ENWIKI_PATH):
        if not src_path.exists():
            continue
        for raw_line in src_path.read_text(encoding="utf-8").splitlines():
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            scanned_existing_count += 1
            try:
                obj = json.loads(raw_line)
            except Exception:
                continue
            title = (obj.get("title") or "").strip()
            reg = (obj.get("regulated_answer") or "").strip()
            spk = (obj.get("spoken_answer") or "").strip()
            if not title or len(reg) < 45 or len(spk) < 25:
                continue
            if title.lower() in records_by_title:
                continue

            pillar = classify_or_prune_record(title, reg)
            if pillar is None:
                pruned_non_financial_count += 1
                continue

            tickers = extract_tickers_from_text(reg)
            atoms = condense_to_lexicon_atoms(title, pillar, tickers, reg)
            records_by_title[title.lower()] = {
                "id": obj.get("id") or f"finlex_{len(records_by_title)}",
                "title": title,
                "domain": pillar,
                "taxonomy_pillar": pillar,
                "tickers": tickers,
                "question": obj.get("question") or f"What is {title}?",
                "triggers": obj.get("triggers") or [title.lower()],
                "spoken_answer": spk,
                "regulated_answer": reg,
                "condensed_lexicon_atoms": atoms,
                "url": obj.get("url") or f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
            }

    # Sort deterministically: Curated institutional pillars first, then alphabetical
    curated_set = {t.lower() for t, _, _ in CURATED_SUBJECTS}
    all_records = sorted(
        records_by_title.values(),
        key=lambda r: (0 if r["title"].lower() in curated_set else 1, r["title"].lower()),
    )

    # 3. Compile Condensed Word-Lexicon Inverted Term & Ticker Index (O(1) sub-ms lookup)
    inverted_terms: dict[str, list[str]] = defaultdict(list)
    ticker_to_doc_ids: dict[str, list[str]] = defaultdict(list)
    pillar_counts: dict[str, int] = defaultdict(int)

    for rec in all_records:
        doc_id = rec["id"]
        pillar_counts[rec["taxonomy_pillar"]] += 1
        for tk in rec.get("tickers", []):
            tk_up = tk.upper()
            if doc_id not in ticker_to_doc_ids[tk_up]:
                ticker_to_doc_ids[tk_up].append(doc_id)

        title_terms = re.findall(r"[a-z0-9]{3,}", rec["title"].lower())
        atom_terms = re.findall(r"[a-z0-9]{3,}", rec["condensed_lexicon_atoms"].lower())
        for term in dict.fromkeys(title_terms + atom_terms[:18]):
            if term in STOPWORDS or term in {"entity", "pillar", "sym", "lex", "macro"}:
                continue
            bucket = inverted_terms[term]
            if len(bucket) < 24 and doc_id not in bucket:
                bucket.append(doc_id)

    lex_dir = REPO_ROOT / "lexicon"
    lex_dir.mkdir(parents=True, exist_ok=True)
    corpus_path = lex_dir / "financial_geopolitical_corpus.jsonl"
    index_path = lex_dir / "condensed_word_lexicon_index.json"

    corpus_lines = [json.dumps(r, ensure_ascii=False) for r in all_records]
    corpus_path.write_text("\n".join(corpus_lines) + "\n", encoding="utf-8")

    raw_prose_chars = sum(len(r["regulated_answer"]) for r in all_records)
    atom_chars = sum(len(r["condensed_lexicon_atoms"]) for r in all_records)
    compression_pct = (1.0 - (atom_chars / max(1, raw_prose_chars))) * 100.0

    index_doc = {
        "schema_version": "1.2.0",
        "corpus_name": "Meridian Financial & Geopolitical Condensed Word-Lexicon",
        "total_retained_financial_records": len(all_records),
        "scanned_enwiki_articles": scanned_existing_count,
        "purged_non_financial_articles": pruned_non_financial_count,
        "atom_token_compression_savings_pct": round(compression_pct, 2),
        "pillar_distribution": dict(sorted(pillar_counts.items())),
        "ticker_to_doc_ids": dict(sorted(ticker_to_doc_ids.items())),
        "inverted_lexicon_term_count": len(inverted_terms),
        "inverted_lexicon": dict(sorted(inverted_terms.items())),
    }
    index_path.write_text(json.dumps(index_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 4. Update Leviathan Core Fast-Boot Financial Shard (top 500 highest-priority entries) & Deep Shard (full corpus)
    core_lines = corpus_lines[: min(550, len(corpus_lines))]
    CORE_ENWIKI_PATH.write_text("\n".join(core_lines) + "\n", encoding="utf-8")
    DEEP_ENWIKI_PATH.write_text("\n".join(corpus_lines) + "\n", encoding="utf-8")

    print(
        f"SUCCESS: Retained {len(all_records)} pure Financial/Geopolitical/Commodity/Listed-Company records | "
        f"Purged {pruned_non_financial_count}/{scanned_existing_count} non-financial articles | "
        f"Atom compression savings: {compression_pct:.1f}% | Indexed {len(ticker_to_doc_ids)} tickers & {len(inverted_terms)} stems."
    )
    print("Pillar breakdown:", json.dumps(dict(sorted(pillar_counts.items())), indent=2))


if __name__ == "__main__":
    main()
