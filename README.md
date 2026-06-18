# 🛡️ Automated Algorithmic Trading Infrastructure for XAUUSD (Gold)

A production-ready, multi-file algorithmic trading system and quantitative backtesting engine built with **Python** and **MetaTrader 5**. This repository showcases an end-to-end framework translating multi-timeframe technical strategies into rigorous, automated execution nodes with strict prop-firm grade risk controls and LLM telemetry.

---

## 📁 Repository Architecture & File Directory

### 1. `telemetry_radar_node.py` — Visual Reporting & LLM Analytics
* **Purpose:** Handles scheduled market analysis, data visualization, and AI-driven insights.
* **Core Logic:** Pulls live price action via MT5, renders technical charting via `mplfinance`, and pipes structural metrics to the **Gemini 2.5 Flash API**.
* **Key Features:** Generates clean, formatted market update reports every 8 hours, dispatches automated Telegram broadcasts, and isolates charting subplots to prevent runtime memory leaks.

### 2. `sanity_handshake_protocol.py` — Pipeline Diagnostic Script
* **Purpose:** Acts as a pre-flight sanity check to verify cloud API bridges and gateway handshakes before deploying live execution threads.
* **Core Logic:** Tests localized broker connectivity, price stream validity, and enforces structured outputs on language model instances.
* **Key Features:** Employs `Pydantic` schemas (`response_schema`) to force deterministic JSON responses from the AI node, entirely mitigating structural string parsing failures.

### 3. `funding_protector_engine.py` — Account Guardrails & Risk Management
* **Purpose:** A strict utility bot specialized in prop-firm (e.g., FTMO, FundedNext) trailing rules and drawdown mitigation.
* **Core Logic:** Monitors daily performance benchmarks against a static/dynamic starting balance.
* **Key Features:** Implements absolute daily loss circuit breakers (4.5% equity cap), executes automated position liquidation, and includes an automated weekend market-gap close filter.

### 4. `quant_backtest_simulator.py` — Trend-Following Backtest Model
* **Purpose:** Historical simulation engine for a multi-timeframe channel breakout strategy ($M5$ entries filtered by $H4$ macro direction).
* **Core Logic:** Models historical data frames across 5,000 candles with intra-bar breakout checks.
* **Key Features:** Correctly shifts higher timeframe data forward by 1 bar to completely eliminate **Look-Ahead Bias** (`merge_asof` artifacts). Enforces absolute position locks to prevent overlapping trade stacking (unrealistic pyramiding).

### 5. `live_sniper_execution.py` — Production Live Trading Bot
* **Purpose:** The continuous execution system deployed to active live/demo accounts for dynamic trend pullback harvesting.
* **Core Logic:** Monitors real-time closed candle states ($M5$) to find pullbacks to the $EMA50$ when $ADX > 25$.
* **Key Features:** Calculates dynamic contract sizes based on balance risk, rounds SL/TP vectors according to exact broker contract precision (`Digits Precision`), and includes a single-state execution throttle to protect against server spamming.

---

## 🛠️ Technical Stack
* **Language:** Python 3.10+
* **Trading Terminal Interface:** MetaTrader 5 API (`MetaTrader5`)
* **Quantitative Analysis:** `pandas`, `pandas-ta`, `numpy`
* **Structured Data & AI Node Controls:** `pydantic`, `google-genai`
* **Notifications & Telemetry Gateway:** `pyTelegramBotAPI` (Telebot)

---

## 🔒 Security Notice
All private authentication vectors, including `ACCOUNT_ID`, `PASSWORD`, `TELEGRAM_TOKEN`, and `GEMINI_API_KEY` are decoupled from code blocks and managed natively via secure system environment variables (`os.getenv`).
