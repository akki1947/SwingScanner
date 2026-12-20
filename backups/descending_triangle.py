import os
from triangle_core import _fit_triangle, _run_tri_study, _build_tri_report

DESCENDING_TRIANGLE_PATH = os.path.join("public", "descending_triangle.json")

def _detect_descending_triangle(df):
    return _fit_triangle(df, "DESC_TRI")

def _backtest_study(processed):
    return _run_tri_study(processed, "DESC_TRI")

def build_descending_triangle_report(processed, fundamentals, sector_map, updated_ist, session_mode):
    return _build_tri_report(processed, fundamentals, sector_map, updated_ist, session_mode, "DESC_TRI", "Descending Triangle", DESCENDING_TRIANGLE_PATH)