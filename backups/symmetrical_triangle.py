import os
from triangle_core import _fit_triangle, _run_tri_study, _build_tri_report

SYMMETRICAL_TRIANGLE_PATH = os.path.join("public", "symmetrical_triangle.json")

def _detect_symmetrical_triangle(df):
    return _fit_triangle(df, "SYM")

def _backtest_study(processed):
    return _run_tri_study(processed, "SYM")

def build_symmetrical_triangle_report(processed, fundamentals, sector_map, updated_ist, session_mode):
    return _build_tri_report(processed, fundamentals, sector_map, updated_ist, session_mode, "SYM", "Symmetrical Triangle", SYMMETRICAL_TRIANGLE_PATH)