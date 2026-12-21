import os
from triangle_core import _fit_triangle, _run_tri_study, _build_tri_report

TRI_PATH = os.path.join("public", "ascending_triangle.json")

def find_latest_ascending_triangle(df):
    return _fit_triangle(df, "ASC_TRI")

def backtest_ascending_triangle_history(processed):
    return _run_tri_study(processed, "ASC_TRI")

def build_ascending_triangle_report(processed, fundamentals, sector_map, updated_ist, session_mode):
    return _build_tri_report(processed, fundamentals, sector_map, updated_ist, session_mode, "ASC_TRI", "Ascending Triangle", TRI_PATH)
