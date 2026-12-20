import os
from channel_core import _fit_channel, _run_study, _build_report
DESCENDING_CHANNEL_PATH = os.path.join("public", "descending_channel.json")
def _detect_descending_channel(df): return _fit_channel(df, "DESC")
def _backtest_study(processed): return _run_study(processed, "DESC")
def build_descending_channel_report(processed, fundamentals, sector_map, updated_ist, session_mode):
    return _build_report(processed, fundamentals, sector_map, updated_ist, session_mode, "DESC", "Descending Channel", DESCENDING_CHANNEL_PATH)