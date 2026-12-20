#!/usr/bin/env python3
from pattern_tracker import run_from_cache

def main():
    res = run_from_cache()
    s = res["summary"]
    print(f"PATTERN LEDGER UPDATED | Total: {s['total']} | Open: {s['open']} | Closed: {s['closed']} | Win Rate: {s['win_rate']}%")
    for name, st in res["by_pattern"].items():
        print(f"  {name:20s} | total={st['total']} open={st['open']} closed={st['closed']} win={st['win_rate']}% avg={st['avg_return_pct']}%")

if __name__ == "__main__":
    main()
