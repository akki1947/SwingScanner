# Chart Patterns - Flat Base (public/flat-base.html)

## Synopsis
Isolated end-of-day Nifty 500 scanner (flat_base.py, run_flat_base.py) writing to public/flat_base.json without altering / (public/results.json). Flags tight sideways bases (25-65 sessions, 4%-15% depth) near the base ceiling or freshly clearing it, with Base Floor stop, 1x depth target, capital/risk share sizing, and 0.45% round-trip cost in the historical study.

## Progress
- **[2026-12-16] v4.2.0:** Added flat_base.py, run_flat_base.py, pure-ASCII public/flat-base.html, and weekday scan step in .github/workflows/daily_scan.yml.
- **[2026-12-17] v4.5.0:** Switched to causal 3-state engine (CONFIRMED, DEVELOPING, REJECTED) and new-tab NSE India ticker links with clipboard copy.
- **[2026-12-17] v4.12.0:** Added >= 15% prior advance gate, >= 60% upper-half closes, depth/ATR(14) <= 6.5, tightest-window selection, ISO dates, and unified live/backtest detector.
