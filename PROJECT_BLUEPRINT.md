# Stock Scanner (`akki1947/SwingScanner`) - Project Blueprint & Engineering Standard

**Presented by:** Faiz Akram  
**Current Version:** `v4.81.0`  
**Last Updated:** 29 Dec 2026  
**Repository:** `https://github.com` (`main` -> Vercel auto-deploy)  
**Local Workspace:** `C:\Users\hp\Documents\SwingScreener`

---

## 1. Project Overview & Technical Framework
An institutional-grade, automated end-of-day and intraday-assisted Indian equity (**NSE `.NS` / BSE `.BO`, ~988 symbols**) technical screening, Smart Money Concepts (SMC), sector rotation, market breadth, and chart-pattern intelligence portal built with a zero-paid-API Python + React 18 + Vercel Edge architecture.

### Core Technology Stack
- **Backend Quantitative Engine:** Python 3.11+ (`numpy`, `pandas`, `requests`, `yfinance`, `pickle` binary caches, JSON static feeds).
- **Frontend JAMstack (`public/`):**
  - **Minimal HTML + React 18 Architecture:** New and refactored pages (`smc-ema-9-21.html`, `screener.html`, `golden-cross-swing.html`, `fresh-golden-cross.html`, `industry-pulse.html`, `sector-pulse.html`, `indices-pulse.html`, `strategic-scan.html`, `multi-year-flat-base.html`, `multi-year-asc-base.html`, `decade-cup-handle.html`, `smallcap-turnaround-base.html`) use minimal HTML shells (`<20` lines mounting `<div id="root"></div>` + React 18 UMD CDN) driven by external pure-ASCII JavaScript files (`React.createElement`).
  - **Unified Site Shell (`public/site-shell.js` & `public/site-shell.css`):** Injects category-scoped top navigation, footer links, and the universal **Trade Status & Exit Legend** (`OPEN`, `TARGET`, `BE_TRAIL`, `STOP`, `TIME_EXIT`) across all scanner pages.
  - **Serverless Live Quote Edge Proxy (`api/live-quotes.js`):** Routes browser live quote requests through Vercel Edge CDN (`s-maxage=30, stale-while-revalidate=60`) with dual Yahoo host failover (`query1`/`query2`), tab-visibility pause (`document.visibilityState === 'hidden'`), and `public/results.json` fallback.

---

## 2. Data Collection & 6-Layer Anti-Blocking Architecture
To collect and process **~988 NSE/BSE stocks** (both 2-year daily data and 5-year historical data) without triggering rate limits (`HTTP 429`), IP blocks, or hung network calls, the system enforces a 6-layer pipeline:

1. **Chunked Multi-Symbol Batching (`fetcher.py`):** Groups tickers into controlled batches (`fetch_batches`) with randomized jitter delays (`1.2s-2.5s`) and exponential backoff, reducing ~1,000 API calls to ~20-25 batch requests.
2. **Global Socket Timeout Guard (`socket.setdefaulttimeout(20)`):** Enforced at line 1 of `main.py`, `run_all_patterns.py`, and `run_lab.py` so a stalled upstream socket never freezes the runner.
3. **Single-Fetch Shared Disk Caching (`ohlcv_cache.pkl` & `ohlcv_5y_cache.pkl`):**
   - `main.py` fetches the market once per run (`2y` daily bars with IST intraday pro-rata volume scaling between `9:15 AM` and `3:30 PM IST`) and saves `ohlcv_cache.pkl`.
   - `run_all_patterns.py` loads `ohlcv_cache.pkl` from disk (`< 6h` TTL) in `< 0.5s` with **zero additional network requests**.
   - Historical 5-year walk-forward backtests read from `ohlcv_5y_cache.pkl` (`917` NSE symbols + `^NSEI`, `1,234` bars, `2021-2026`).
4. **Persistent Fundamental & Sector Metadata Caching (`fund_cache.json`, `nifty500_sector_cache.json`, `nifty500_industry_cache.json`):** Caches Screener.in ratios (`MCap`, `ROE`, `ROCE`, debt, `passed` flag) and NSE sector/industry mappings locally in JSON (capping live refreshes to `80` uncached tickers per run with 25-ticker incremental saves).
5. **GitHub Actions Cross-Run Artifact Caching & Extended Timeout (`.github/workflows/daily_scan.yml`):**
   - Scheduled Mon-Fri at `11:15 UTC` (`4:45 PM IST`), `12:35 UTC` (`6:05 PM IST`), and `14:15 UTC` (`7:45 PM IST`), plus `workflow_dispatch`.
   - `actions/cache@v4` persists `ohlcv_5y_cache.pkl`, `ohlcv_cache.pkl`, `fund_cache.json`, and `nifty500_sector_cache.json` across runs with `timeout-minutes: 90` and `concurrency: cancel-in-progress: false`.
6. **5-Year Study Preservation Guard (`run_all_patterns.py`):** Automatically snapshots verified non-zero 5-year study metrics before running builders and restores them if a fresh runner ever lacks `ohlcv_5y_cache.pkl`, preventing `0`-trade overwrites.

---

## 3. Security, Hygiene & Engineering Governance Rules (Mandatory)
1. **Secrets & Credential Isolation:** All sensitive keys (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `RESEND_API_KEY`, `ALERT_EMAIL_TO`, `ALERT_EMAIL_FROM`) are stored exclusively in **GitHub Repository Secrets** and injected via environment variables at runtime (`notifier.py`). Zero credentials in source code.
2. **Explicit User Consent Before Git Push:** Never execute `git commit` or `git push` automatically. All code edits, builds, and backtests stay local on disk until the user explicitly replies `"push"` or `"commit"`.
3. **Mandatory Pre-Commit Hygiene Gate:**
   - All modified `.py` files must pass `python -m py_compile`.
   - All modified `.js` files must pass `node --check`.
   - All `.html` and `.js` files must contain **0 non-ASCII bytes (`byte > 127`)** and **no UTF-8 BOM** (`New-Object System.Text.UTF8Encoding($false)`).
   - Update `PROJECT_LOG.md` and `PROJECT_BLUEPRINT.md` on every release.
   - Prune `backups/` to retain strictly the **3 newest** backup directories.
4. **No Blind Patching & Concise Output:** Always inspect existing target files (`Get-Content` / `Select-String`) before patching. Keep terminal outputs concise and scannable.
5. **Self-Explanatory UI Standards:**
   - Universal **Trade Status & Exit Legend** (`OPEN`, `TARGET`, `BE_TRAIL`, `STOP`, `TIME_EXIT`) displayed near scan results across all scanner pages (`public/site-shell.js`).
   - Performance Trackers display **`Target Achieved`** (`ACHIEVED` vs. `NOT ACHIEVED (+X.X%)`) backed by `target_achieved` and `target_gap_pct` in `pattern_tracker.py` (`public/pattern_ledger.json`).

---

## 4. Quantitative Backtesting & Trading Regulations
- **Zero-Lookahead Execution:** All signals evaluate strictly causal data up to bar `t` and enter on **`t+1` Open** (skipping runaway gaps `> 2.5%` above signal close).
- **Transaction Friction:** Every backtest trade deducts **`0.45%` NSE round-trip transaction costs** (`ROUND_TRIP_COST = 0.0045` covering STT, brokerage, exchange fees, stamp duty, and GST).
- **Bar-by-Bar 5-Year Walk-Forward Engine:** Backtests scan bar-by-bar across all trading days in `ohlcv_5y_cache.pkl` (`2021-2026`), never monthly strided snapshots.
- **Strict Swing Holding Window:** Keep swing holding horizons short (**`22-30` trading days**) and avoid `75-90` day long holds.
- **Institutional Quality & Regime Gates:** `MIN_PRICE_INR = 100`, `MIN_TURNOVER_INR = Rs 2 Cr`, `MCap >= Rs 3,000 Cr`, fundamental `PASS` (`ROE >= 12%` or `ROCE >= 14%` on momentum/channel models), and `Nifty > 50-SMA` bull regime filter.
- **Visual Chart Leakage Audits:** Audit best, moderate, and worst backtest trades against TradingView charts (`PVT`, `RSI`, `20/50/200 EMAs`, and overhead resistance) to eliminate false-positive range leakages.

---

## 5. Module Map & Active 23-Scanner Standings (`v4.80.0`)
*(Legacy `EMA(20x50) Crossover` was retired in `v4.80.0` and replaced by `9 & 21 EMA Crossover (SMC)`.)*

### Core Orchestration & Tracking
- `main.py` / `indicators.py` / `engine.py` / `config.py` -> `public/results.json`
- `universe.py` / `fetcher.py` / `fundamentals.py` -> `ohlcv_cache.pkl`, `ohlcv_5y_cache.pkl`, `fund_cache.json`, `nifty500_sector_cache.json`
- `breadth.py` / `sectors.py` / `industry_pulse.py` / `sector_lab.py` -> `public/breadth.json`, `public/breadth_history.json`, `public/sector_race.json`, `public/sector_inflection.json`, `public/industry_pulse.json`, `public/sector_lab.json`
- `tracker.py` & `pattern_tracker.py` -> `public/ledger.json` & `public/pattern_ledger.json` (with `target_achieved`)
- `run_all_patterns.py` / `carousel_cards.py` / `notifier.py` -> 23 scanners + Telegram/Resend briefings with NSE holiday guard

### Calibrated Scanners (`70.8%` - `100.0%` 5-Year Win Rate)
1. **Multi-Year Flat Base** (`multi_year_flat_base.py`): `100.0%` win (`2` trades, `+11.46%` avg net)
2. **Decade Cup & Handle** (`decade_cup_handle.py`): `100.0%` win (`2` trades, `+8.83%` avg net)
3. **Ascending Channel** (`channel_core.py`, `ascending_channel.py`): `100.0%` win (`12` bar-by-bar trades, `+2.89%` avg net)
4. **Descending Channel** (`channel_core.py`, `descending_channel.py`): `100.0%` win (`1` trade, `+2.35%` avg net)
5. **Fresh Golden Cross** (`fresh_golden_cross.py`): `88.9%` win (`9` trades, `+2.55%` avg net)
6. **9 & 21 EMA Crossover (SMC)** (`smc_ema_9_21.py`, `public/smc-ema-9-21.html`, `public/smc-ema-9-21.js`): `87.5%` win (`8` trades, `+3.21%` avg net - 5-step Liquidity Sweep -> 65D BOS -> 9/21 EMA cross & clean 21-EMA hold -> Bullish FVG + dynamic EMA retest)
7. **Small-Cap Turnaround Base** (`smallcap_turnaround_base.py`): `87.0%` win (`23` trades, `+16.27%` avg net)
8. **Ascending Triangle** (`triangle_core.py`, `ascending_triangle.py`): `85.7%` win (`7` trades, `+3.41%` avg net)
9. **Horizontal Channel** (`channel_core.py`, `horizontal_channel.py`): `83.3%` win (`6` bar-by-bar trades, `+7.28%` avg net)
10. **Golden Cross Pullback** (`golden_cross_swing.py`): `81.5%` win (`27` trades, `+1.45%` avg net)
11. **Multiple Bottom** (`multiple_bottom.py`): `80.0%` win (`5` trades, `+4.05%` avg net)
12. **Darvas Box** (`darvas_box.py`): `77.8%` win (`9` trades, `+3.21%` avg net)
13. **Bullish TK Cross (Strong Buy)** (`ichimoku_tk_cross.py`): `76.5%` win (`34` trades, `+1.92%` avg net)
14. VCP Tightening Pivot (vcp_screener.py): 75.0% win (4 trades, +6.35% avg net)
15. Flat Base (flat_base.py): 75.0% win (8 trades, +2.88% avg net)
16. Tweezers Bottom (tweezer_bottom.py): 75.0% win (8 trades, +1.98% avg net)
17. Multiple Top (multiple_top.py): 75.0% win (4 trades, +1.67% avg net)
18. Kijun-sen Bounce (ichimoku_kijun_bounce.py): 70.8% win (24 trades, +2.45% avg net)

Next Calibration Backlog

- Multi-Layer Bullish Confluence (confluence_screener.py): 69.7% win (66 trades, +1.28% avg net)
- Symmetrical Triangle (triangle_core.py, symmetrical_triangle.py): 66.7% win (9 trades, +1.99% avg net)
- Bullish Kumo Cloud Breakout (ichimoku_kumo_breakout.py): 64.3% win (14 trades, +1.57% avg net)
- Descending Triangle (triangle_core.py, descending_triangle.py): 57.1% win (14 trades, -0.58% avg net) & Descending Channel (bar-by-bar expansion)