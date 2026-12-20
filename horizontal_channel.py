import os
from channel_core import _fit_channel, _run_study, _build_report
HORIZONTAL_CHANNEL_PATH = os.path.join("public", "horizontal_channel.json")
def _detect_horizontal_channel(df): return _fit_channel(df, "HORIZ")
def _backtest_study(processed): return _run_study(processed, "HORIZ")
def build_horizontal_channel_report(processed, fundamentals, sector_map, updated_ist, session_mode):
    return _build_report(processed, fundamentals, sector_map, updated_ist, session_mode, "HORIZ", "Horizontal Channel", HORIZONTAL_CHANNEL_PATH)