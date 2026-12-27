# Meridian Financial & Geopolitical Condensed Word-Lexicon

[![Schema v1.2.0](https://img.shields.io/badge/Lexicon_Schema-v1.2.0-0ea5e9)](#condensed-word-lexicon-architecture)
[![Domain Purity](https://img.shields.io/badge/Domain_Filter-100%25_Capital_Markets_%26_Macro-10b981)](#seven-institutional-taxonomy-pillars)

**Meridian Financial & Geopolitical Condensed Word-Lexicon** is an offline-ready, deterministically pruned encyclopedic and market-ontology database engineered for low-latency quantitative trading assistants, neuromorphic multi-agent coordinators, and institutional macro-research pipelines.

Unlike raw encyclopedic dumps—which carry tens of gigabytes of non-financial articles across mythology, theology, anatomy, clinical biology, entertainment, and sports trivia—this repository applies strict **domain-proximity map-grep pruning** and compiles retained articles into a dual-layer **Condensed Word-Lexicon** representation that both local on-device inference engines and cloud frontier models parse in sub-millisecond time.

---

## Seven Institutional Taxonomy Pillars

Every entry in [`lexicon/financial_geopolitical_corpus.jsonl`](lexicon/financial_geopolitical_corpus.jsonl) must demonstrate direct capital-markets, sovereign-policy, commodity-supply-chain, or listed-equity proximity across one of seven canonical domains:

1. **`CentralBanksAndMonetaryPolicy`** — Federal Reserve System history, every Chair of the Federal Reserve (Hamlin, Eccles, Martin, Volcker, Greenspan, Bernanke, Yellen, Powell), FOMC mechanics, SOFR/EFFR, Treasury yield-curve structure, quantitative easing/tightening, ECB, Bank of Japan, Bank of England, People's Bank of China, Swiss National Bank, Bank Indonesia, Monetary Authority of Singapore, Bretton Woods, and sovereign reserve regimes.
2. **`GlobalFinancialRegulation`** — SEC, CFTC, FDIC, FINRA, OCC, Otoritas Jasa Keuangan (OJK), Bappebti, Bank for International Settlements (BIS), IMF, World Bank, Basel III capital standards, Dodd-Frank, Glass-Steagall, Sarbanes-Oxley, MiFID II, central clearing counterparties, and market-integrity frameworks.
3. **`GeopoliticsAndSovereignMacro`** — Maritime energy and trade chokepoints (Strait of Hormuz, Suez Canal, Panama Canal, Strait of Malacca, Taiwan Strait), OPEC, G7/G20, BRICS, SWIFT settlement rails, sovereign wealth funds, tariff and sanctions transmission, balance-of-payments dynamics, and petrodollar recycling.
4. **`CommoditiesAndPhysicalMaterials`** — Energy benchmarks (WTI, Brent Crude, Henry Hub Natural Gas, LNG), precious and monetary metals (Gold, Silver, Platinum, Palladium), industrial and battery materials (Copper, Lithium, Nickel, Cobalt, Uranium, Rare-Earth Elements, Iron Ore, Aluminum), agricultural futures (Wheat, Soybeans, Corn, Coffee, Cocoa), commercial real property, and Real Estate Investment Trusts (REITs).
5. **`QuantStrategiesAndMicrostructure`** — Statistical arbitrage, market making, high-frequency trading, pairs trading, momentum and mean-reversion models, FX carry, Black-Scholes-Merton option pricing and Greeks, implied volatility surfaces, Kelly criterion, VaR / Expected Shortfall, limit-order-book microstructure, dark pools, and smart order routing.
6. **`ListedCorporationsAndFortune500`** — NASDAQ-100, S&P 500, Fortune 500, and flagship international exchange-listed enterprises preserved with explicit ticker-symbol cross-references (`AAPL`, `MSFT`, `NVDA`, `GOOGL`, `AMZN`, `META`, `TSLA`, `AVGO`, `TSM`, `ASML`, `JPM`, `GS`, `BLK`, `BRK.B`, `XOM`, `BBCA.JK`, etc.).
7. **`BankingAndMarketInfrastructure`** — Repurchase (repo) markets, prime brokerage, global equity/derivatives exchanges (CME, Nasdaq, NYSE, ICE, LME, IDX), DTCC/Euroclear settlement infrastructure, and institutional digital-asset settlement rails.

---

## Condensed Word-Lexicon Architecture

Each JSONL record pairs human-readable / voice-ready prose (`spoken_answer`, `regulated_answer`) with a stopword-stripped, high-density **Condensed Lexicon Atom** (`condensed_lexicon_atoms`) and an $O(1)$ pre-indexed lookup dictionary ([`lexicon/condensed_word_lexicon_index.json`](lexicon/condensed_word_lexicon_index.json)):

```text
ENTITY:Federal Open Market Committee | PILLAR:CentralBanksAndMonetaryPolicy | SYM:FOMC,FEDFUNDS | LEX:Federal Open Market Committee branch Reserve System determines direction monetary policy...
```

### Key Retrieval Properties
- **$O(1)$ Ticker & Stem Resolution:** `ticker_to_doc_ids` and `inverted_lexicon` resolve instrument symbols (`NVDA`, `CL=F`, `SOFR`, `UST10Y`, `BBCA.JK`) and macro stems directly to document IDs without full-corpus scans.
- **50%+ Prompt Token Reduction:** Passing `condensed_lexicon_atoms` into local or cloud AI context windows preserves entity, ticker, and causal-mechanism density while cutting prompt token burn by more than half.
- **Deterministic Map-Grep Reproducibility:** Run `python3 scripts/compile_financial_lexicon.py` against any offline `WikiExtractor` `enwiki-latest-pages-articles.xml.bz2` shard directory to regenerate and validate the pruned corpus.

---

## Attribution & Licensing

- Underlying encyclopedic extracts derive from English Wikipedia contributors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), with individual article provenance URLs preserved on every JSONL record (`url`).
- Compiler pipeline and lexicon indexing schema: Copyright (c) 2025 Lance Thomas Davidson. All Rights Reserved.
