# Stock Scanner (`akki1947/SwingScanner`) — Project Blueprint & Engineering Standard

**Presented by:** Faiz Akram  
**Current Version:** `v4.29.0`  
**Last Updated:** 20 Dec 2026  
**Repository:** `https://github.com` (`main` -> Vercel auto-deploy)  
**Local Workspace:** `C:\Users\hp\Documents\SwingScreener`

---

## 1. Project Synopsis & Architecture
An automated end-of-day and intraday-assisted Indian equity (NSE/BSE Nifty 500) technical screening, sector rotation, market breadth, and chart-pattern intelligence portal built with a zero-paid-API Python + Vanilla JS + Vercel Edge architecture.

### Core Directory Structure
* **`main.py`**: Orchestrates Nifty 500 OHLCV batch fetching (`fetcher.py`), fundamental filtering (`fundamentals.py`), multi-horizon swing/monthly/positional scans (`indicators.py`, `engine.py`), 14-sector NSE rotation matrix (`sectors.py`), 23-asset INR bubble feed (`build_market_bubbles`), market breadth (`breadth.py`), and JSON output (`public/results.json`).
* **`config.py` / `indicators.py` / `engine.py`**: Institutional Stage-2 trend & momentum engine (`ADX > 20` & rising, dual `20d/50d` volume surge, `rs21`/`rs63` Nifty alpha, zero-lookahead daily cross-sectional RS rank backtesting with `0.35%` round-trip friction).
* **`sectors.py` & `public/sector-pulse.html`**: 14-sector NSE Rotation Matrix (`EMA(3)`-smoothed `10D RS` vs `30D RS` against `^NSEI`, cap-weighted basket fallback for `NIFTY Media` & `NIFTY Cmdty`, 5-session rotation tail `(rs30_t5, rs10_t5)` -> `(rs30, rs10)`, absolute DMA trend status, and interactive 2D RRG quadrant SVG).
* **`api/live-quotes.js` & `public/home.html`**: Vercel serverless endpoint with `30s` edge CDN cache (`s-maxage=30, stale-while-revalidate=60`) + dual Yahoo host failover (`query1`/`query2`), feeding 23 live INR-denominated floating neon bubbles (`NIFTY 50`, `SENSEX`, `INDIA VIX`, `GOLD Rs/10g`, `SILVER Rs/kg`, broad & sectoral Nifty indices) with `Size: S/M/L` and `1D % / 10D %` controls.
* **`public/index.html` & `public/welcome.html`**: Landing hero featuring the forward/reverse typewriter credit (`Presented by: Faiz Akram`) and top category navigation pills (`Home`, `Swing Trade`, `Momentum`, `Market Breadth`, `Chart Pattern`).
* **`public/site-shell.js` & `public/site-shell.css`**: Unified dark monochrome navigation header and footer across all scanner pages, routing `Home` and `Back To Home` to `/home.html`.
* **`backups/`**: In-repo backup directory storing only the latest **3** timestamped snapshots of `*.py` and `public/`.

---

## 2. Engineering Rules & Guardrails (Mandatory)
1. **No Blind Patching:** Always inspect target files/lines on disk before editing; never assume file contents or line numbers.
2. **Zero-Lookahead Backtesting:** Every historical backtest must use point-in-time Nifty regime filters, daily cross-sectional RS percentile ranks (`rs63_mat.rank(axis=1)`), next-day `open[i+1]` entries with `>3%` gap-up skips, and `0.35%` round-trip transaction costs.
3. **Strict ASCII & Syntax Gate Before Push:**
   * All `.py` files must pass `py_compile`.
   * All `.json` files in `public/` must parse cleanly with zero `NaN`/`Infinity` tokens.
   * All `.js` files (`public/*.js` and `api/*.js`) must contain `0` non-ASCII bytes (`<= 127`) and pass `node --check`.
   * Every inline `<script>` inside `public/*.html` must pass `node --check`.
4. **Local Backup Policy:** Maintain strictly the **3 newest** backup snapshots inside `C:\Users\hp\Documents\SwingScreener\backups\` (tracked in Git) and prune older ones automatically.
5. **Anti-Blocking Live Data Policy:** Never poll upstream financial hosts directly from client browsers; route live quote requests through `/api/live-quotes` with `s-maxage=30`, multi-host failover, tab-visibility pause (`document.visibilityState === 'hidden'`), and automatic `public/results.json` fallback.

---

## 3. Current Development Status (`v4.26.0`)
* **[DONE] Swing / Monthly / Positional Engine (`v4.22.0`)**: Upgraded to positive net expectancy across all 3 horizons (`SWING +0.76%`, `MONTHLY +0.86%`, `POSITIONAL +0.90%` per trade after costs).
* **[DONE] 14-Sector NSE Rotation Matrix (`v4.24.0`)**: EMA-smoothed `10D vs 30D RS` cards + 2D RRG quadrant scatter plot with 5-day rotation tails.
* **[DONE] INR Market Pulse Bubbles (`v4.25.0`)**: Dedicated `/home.html` with 23 floating jewel-tone orbs (no red/green), real-time INR pricing, and `S/M/L` + `1D%/10D%` controls.
* **[DONE] Welcome Hero & Global Home Navigation (`v4.26.0`)**: Forward/reverse typewriter credit (`Presented by: Faiz Akram`) in the top badge of `index.html`/`welcome.html` and `Home` pill routing across all scanner pages.

---

## 4. Planned Future Updates (Backlog)
1. **[DONE v4.29.0] Multiple Bottom & Multiple Top Scanner (`multiple_bottom.py`, `multiple_top.py`, `multiple-bottom.html`, `multiple-top.html`)**: ATR-normalized horizontal zones, 100-pt Institutional Absorption/Exhaustion scoring (Wick Absorption/Rejection %, Touch Volume Decay %, RSI Divergence, Up/Down Volume Ratio), pure bearish breakdown/distribution logic on Multiple Top, and 11-column streamlined institutional UI.
2. **Channel Scanners (`ascending-channel.html`, `descending-channel.html`, `horizontal-channel.html`)**: Audit parallel trendline slope tolerances, minimum touchpoints (`>= 4` alternating pivots), and breakout/breakdown triggers.
3. **Triangle Scanners (`ascending-triangle.html`, `symmetrical-triangle.html`, `descending-triangle.html`)**: Fine-tune apex convergence ratios (`60%–85%` of triangle length), contraction volume profile, and false-breakout filters.
4. **Pattern Ledger & Accuracy Tracking (`pattern_tracker.py`, `pattern-tracker.html`)**: Standardize post-signal forward return tracking across all chart pattern modules.