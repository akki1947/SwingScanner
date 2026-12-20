import json
import os
from PIL import Image, ImageDraw, ImageFont

SLIDE_DIR = os.path.join("public", "slides")
SHEET_PATH = os.path.join(SLIDE_DIR, "daily_briefing.png")
W, H = 1200, 1500

BG = (9, 13, 20)
CARD = (16, 23, 34)
ALT = (22, 31, 46)
BORDER = (38, 52, 74)
TXT = (234, 240, 248)
MUTED = (148, 163, 184)
CYAN = (56, 189, 248)
GREEN = (34, 197, 94)
RED = (248, 113, 113)
AMBER = (251, 191, 36)
PURPLE = (167, 139, 250)

def _font(size: int, bold: bool = False):
    paths = (
        ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        if bold
        else ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    )
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def _pattern_counts() -> list[tuple[str, int, int, int]]:
    specs = (
        ("Darvas Box", os.path.join("public", "darvas_box.json")),
        ("Flat Base", os.path.join("public", "flat_base.json")),
        ("Ascending Triangle", os.path.join("public", "ascending_triangle.json")),
        ("Symmetrical Triangle", os.path.join("public", "symmetrical_triangle.json")),
        ("Descending Triangle", os.path.join("public", "descending_triangle.json")),
        ("Multiple Bottom", os.path.join("public", "multiple_bottom.json")),
        ("Multiple Top", os.path.join("public", "multiple_top.json")),
        ("Ascending Channel", os.path.join("public", "ascending_channel.json")),
        ("Descending Channel", os.path.join("public", "descending_channel.json")),
        ("Horizontal Channel", os.path.join("public", "horizontal_channel.json")),
    )
    out = []
    for label, path in specs:
        if not os.path.exists(path):
            continue
        try:
            sm = json.loads(open(path, encoding="utf-8").read()).get("summary", {})
            out.append((
                label,
                int(sm.get("confirmed", sm.get("fresh_breakout", 0))),
                int(sm.get("developing", sm.get("near_breakout", 0))),
                int(sm.get("rejected", 0)),
            ))
        except Exception:
            pass
    out.sort(key=lambda x: (x[1], x[2]), reverse=True)
    return out

def _breadth_rows() -> tuple[dict, dict]:
    b_path = os.path.join("public", "breadth.json")
    if not os.path.exists(b_path):
        return {}, {}
    try:
        b = json.loads(open(b_path, encoding="utf-8").read())
        rows = {r["index_name"]: r["pct"] for r in b.get("rows", []) if "index_name" in r and "pct" in r}
        return rows, b.get("commentary", {})
    except Exception:
        return {}, {}

def render_carousel(payload: dict) -> list[str]:
    os.makedirs(SLIDE_DIR, exist_ok=True)
    for old in os.listdir(SLIDE_DIR):
        if old.endswith(".png"):
            os.remove(os.path.join(SLIDE_DIR, old))

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle((32, 32, W - 32, H - 32), radius=24, fill=CARD, outline=BORDER, width=2)
    d.rounded_rectangle((32, 32, W - 32, 42), radius=4, fill=CYAN)

    pulse = payload.get("pulse", {})
    status = str(pulse.get("status", "N/A"))
    nifty = f"{float(pulse.get('nifty_close', 0)):,.2f}"
    updated = str(payload.get("updated_ist", ""))
    session = str(payload.get("session_mode", "EOD FINAL"))
    scanned = int(payload.get("scanned", 0))

    d.text((68, 66), "SWINGSCANNER  |  ALPHA TERMINAL", fill=CYAN, font=_font(22, True))
    d.text((68, 100), "Daily Market & Setup Briefing", fill=TXT, font=_font(44, True))
    d.text((68, 156), updated, fill=MUTED, font=_font(21, False))

    sigs = payload.get("signals", {})
    n_sw = len(sigs.get("SWING", []))
    n_mo = len(sigs.get("MONTHLY", []))
    n_po = len(sigs.get("POSITIONAL", []))
    kpis = (
        ("NIFTY REGIME", f"{status} ({nifty})", GREEN if "BULL" in status.upper() else AMBER),
        ("SESSION MODE", session[:24], CYAN),
        ("UNIVERSE", f"{scanned} stocks", PURPLE),
        ("SETUPS (S / 1M / 3M)", f"{n_sw}  /  {n_mo}  /  {n_po}", AMBER),
    )
    kw = 254
    for idx, (k, v, col) in enumerate(kpis):
        x0 = 68 + idx * (kw + 16)
        d.rounded_rectangle((x0, 204, x0 + kw, 294), radius=14, fill=BG, outline=BORDER, width=2)
        d.rectangle((x0, 204, x0 + 6, 294), fill=col)
        d.text((x0 + 20, 218), k, fill=MUTED, font=_font(14, True))
        d.text((x0 + 20, 246), v, fill=col, font=_font(19, True))

    d.text((68, 326), "TOP SETUPS (SORTED BY SCORE)", fill=CYAN, font=_font(20, True))
    cols = (
        (82, "HORIZON"),
        (214, "TICKER"),
        (368, "SETUP"),
        (548, "SCORE"),
        (648, "PRICE"),
        (778, "STOP"),
        (938, "TARGET"),
        (1082, "R:R"),
    )
    d.rounded_rectangle((68, 360, W - 68, 404), radius=8, fill=ALT, outline=BORDER, width=1)
    for cx, label in cols:
        d.text((cx, 372), label, fill=MUTED, font=_font(15, True))

    combined = []
    badge_map = (("SWING", "SWING", CYAN), ("MONTHLY", "1-MONTH", PURPLE), ("POSITIONAL", "3-MONTH", AMBER))
    for h_key, h_lbl, h_col in badge_map:
        for s in sigs.get(h_key, []):
            combined.append((float(s.get("score", 0) or 0), h_lbl, h_col, s))
    combined.sort(key=lambda item: item[0], reverse=True)
    combined = combined[:10]

    ry = 416
    if not combined:
        d.rounded_rectangle((68, ry, W - 68, ry + 64), radius=10, fill=BG, outline=BORDER, width=1)
        d.text((90, ry + 20), "No 10%+ momentum setups met all filters in this session.", fill=MUTED, font=_font(19, False))
        ry += 82
    else:
        for i, (score, h_lbl, h_col, s) in enumerate(combined):
            row_bg = BG if i % 2 == 0 else (13, 19, 29)
            d.rounded_rectangle((68, ry, W - 68, ry + 54), radius=8, fill=row_bg, outline=BORDER, width=1)
            rk = float(s.get("risk_pct", 0) or 0)
            rw = float(s.get("reward_pct", 0) or 0)
            rr = f"{(rw / rk):.1f}R" if rk > 0 else "-"
            d.text((82, ry + 17), h_lbl, fill=h_col, font=_font(15, True))
            d.text((214, ry + 16), str(s.get("ticker", ""))[:12], fill=TXT, font=_font(18, True))
            d.text((368, ry + 17), str(s.get("setup", ""))[:16], fill=MUTED, font=_font(15, False))
            d.text((548, ry + 16), f"{score:.1f}", fill=AMBER, font=_font(18, True))
            d.text((648, ry + 17), f"{float(s.get('close', 0)):,.1f}", fill=TXT, font=_font(16, False))
            d.text((778, ry + 17), f"{float(s.get('stop', 0)):,.1f} (-{rk:.1f}%)", fill=RED, font=_font(15, False))
            d.text((938, ry + 17), f"{float(s.get('target', 0)):,.1f} (+{rw:.1f}%)", fill=GREEN, font=_font(15, False))
            d.text((1082, ry + 17), rr, fill=CYAN, font=_font(16, True))
            ry += 60

    py = max(ry + 24, 1044)
    d.text((68, py), "CHART PATTERNS WATCH", fill=PURPLE, font=_font(20, True))
    pats = _pattern_counts()
    pw = 342
    for idx, (pname, conf, dev, rej) in enumerate(pats[:3]):
        px = 68 + idx * (pw + 19)
        d.rounded_rectangle((px, py + 34, px + pw, py + 146), radius=14, fill=BG, outline=BORDER, width=2)
        d.text((px + 20, py + 50), pname, fill=TXT, font=_font(21, True))
        d.text((px + 20, py + 92), f"Conf {conf}   |   Dev {dev}   |   Rej {rej}", fill=CYAN, font=_font(17, True))

    by = py + 176
    b_rows, cm = _breadth_rows()
    d.text((68, by), "MARKET PARTICIPATION & MONEY FLOW", fill=GREEN, font=_font(20, True))
    d.rounded_rectangle((68, by + 34, W - 68, by + 162), radius=14, fill=BG, outline=BORDER, width=2)
    n50 = b_rows.get("NIFTY 50", {})
    mid = b_rows.get("MIDCAP", {})
    d.text(
        (92, by + 52),
        f"Nifty 50 > SMA20/50: {n50.get('sma20', 0)}% / {n50.get('sma50', 0)}%    |    Midcap > SMA20: {mid.get('sma20', 0)}%",
        fill=TXT,
        font=_font(19, True),
    )
    d.text((92, by + 90), f"Flow: {cm.get('cap_flow', '-')}    |    Leaders: {cm.get('rising', '-')}", fill=CYAN, font=_font(17, False))
    d.text((92, by + 122), f"Watch: {cm.get('ready_to_rise', '-')}", fill=MUTED, font=_font(16, False))

    d.line((68, H - 86, W - 68, H - 86), fill=BORDER, width=2)
    d.text((68, H - 68), "End-of-Day Nifty 500 Scan  |  swingscanner.vercel.app/screener.html  |  Educational Research Only", fill=MUTED, font=_font(17, False))

    img.save(SHEET_PATH)
    return [SHEET_PATH]
