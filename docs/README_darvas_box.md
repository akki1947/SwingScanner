# Chart Patterns - Darvas Box (`public/darvas-box.html`)

## Synopsis
Isolated end-of-day Nifty 500 scanner (`darvas_box.py`, `run_darvas.py`) writing to `public/darvas_box.json` without touching the main Stock Screener (`/` or `public/results.json`). Flags stocks near a confirmed Darvas Box ceiling (`NEAR BREAKOUT`) or freshly closing above it (`FRESH BREAKOUT`), using a `50%` box-height stop, `1x` box-height target, capital/risk share sizing, and `0.45%` round-trip cost in the historical box study.

## Progress
- **[2026-12-16] v4.1.0:** Added `darvas_box.py`, `run_darvas.py`, pure-ASCII `public/darvas-box.html`, and weekday workflow step in `.github/workflows/daily_scan.yml`.
- **[2026-12-16] v4.3.1:** Tightened box height cap to 15.0%, added 6-month high proximity filter (within 8%), and added intraday high wick containment.
- **[2026-12-16] v4.4.0:** Switched to causal 3-state classification (CONFIRMED, DEVELOPING, REJECTED) using ATR14-scaled box width, last-10d volume contraction, ceiling touch counts, and floating header tooltips.
