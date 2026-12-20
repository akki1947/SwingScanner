import os
from channel_core import _fit_channel, _run_study, _build_report
ASCENDING_CHANNEL_PATH = os.path.join("public", "ascending_channel.json")
def _detect_ascending_channel(df): return _fit_channel(df, "ASC")
def _backtest_study(processed): return _run_study(processed, "ASC")
def build_ascending_channel_report(processed, fundamentals, sector_map, updated_ist, session_mode):
    return _build_report(processed, fundamentals, sector_map, updated_ist, session_mode, "ASC", "Ascending Channel", ASCENDING_CHANNEL_PATH)