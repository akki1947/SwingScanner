from datetime import datetime, timedelta, timezone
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

def _read_spec_list(specs) -> list[tuple[str, list[str], list[str]]]:
    out = []
    for label, path in specs:
        if not os.path.exists(path):
            continue
        try:
            raw = json.loads(open(path, encoding="utf-8").read())
            setups = sorted(raw.get("setups") or [], key=lambda x: float(x.get("signal_score", 0) or 0), reverse=True)
            conf_syms = [str(s.get("ticker", "")).strip() for s in setups if str(s.get("stage", "")).upper() in ("CONFIRMED", "FRESH_BREAKOUT") and s.get("ticker")]
            dev_syms = [str(s.get("ticker", "")).strip() for s in setups if str(s.get("stage", "")).upper() in ("DEVELOPING", "NEAR_BREAKOUT") and s.get("ticker")]
            out.append((label, conf_syms, dev_syms))
        except Exception:
            pass
    return out

def _candle_and_chart_patterns() -> tuple[list[tuple[str, list[str], list[str]]], list[tuple[str, list[str], list[str]]]]:
    candle_specs = (
        ("Multi-Layer Confluence", os.path.join("public", "confluence.json")),
        ("Tweezers Bottom", os.path.join("public", "tweezer_bottom.json")),
        ("VCP Tightening Pivot", os.path.join("public", "vcp.json")),
        ("Bullish Kumo Breakout", os.path.join("public", "ichimoku_kumo_breakout.json")),
        ("Bullish TK Cross (Strong Buy)", os.path.join("public", "ichimoku_tk_cross.json")),
        ("Kijun-sen Bounce", os.path.join("public", "ichimoku_kijun_bounce.json")),
        ("Golden Cross Pullback", os.path.join("public", "golden_cross_swing.json")),
        ("Fresh Golden Cross", os.path.join("public", "fresh_golden_cross.json")),
        ("EMA(20x50) Crossover", os.path.join("public", "ema_crossover.json")),
    )
    chart_specs = (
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
        ("Multi-Year Flat Base", os.path.join("public", "multi_year_flat_base.json")),
        ("Multi-Year Asc. Base", os.path.join("public", "multi_year_asc_base.json")),
        ("Decade Cup & Handle", os.path.join("public", "decade_cup_handle.json")),
        ("Small-Cap Turnaround", os.path.join("public", "smallcap_turnaround_base.json")),
    )
    candles = _read_spec_list(candle_specs)
    charts = _read_spec_list(chart_specs)
    charts.sort(key=lambda x: (len(x[1]), len(x[2])), reverse=True)
    return candles, charts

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
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    is_post_mkt = (ist_now.weekday() >= 5) or (ist_now.hour > 15) or (ist_now.hour == 15 and ist_now.minute >= 30)
    updated = ist_now.strftime("%d %b %Y, %I:%M %p IST") if is_post_mkt else str(payload.get("updated_ist", ist_now.strftime("%d %b %Y, %I:%M %p IST")))
    session = "EOD POST-MARKET" if is_post_mkt else str(payload.get("session_mode", "EOD FINAL")).split("(")[0].strip()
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
        ("SESSION MODE", session.split("(")[0].strip()[:20], CYAN),
        ("UNIVERSE", f"{scanned} stocks", PURPLE),
        ("SETUPS (S / 1M / 3M)", f"{n_sw}  /  {n_mo}  /  {n_po}", AMBER),
    )
    kw = 254
    for idx, (k, v, col) in enumerate(kpis):
        x0 = 68 + idx * (kw + 16)
        d.rounded_rectangle((x0, 204, x0 + kw, 294), radius=14, fill=BG, outline=BORDER, width=2)
        d.rectangle((x0, 204, x0 + 6, 294), fill=col)
        d.text((x0 + 20, 218), k, fill=MUTED, font=_font(14, True))
        d.text((x0 + 20, 248), v, fill=col, font=_font(16, True))

    d.text((68, 326), "TOP SETUPS (SORTED BY SCORE)", fill=CYAN, font=_font(20, True))
    cols = (
        (86, "HORIZON"),
        (250, "TICKER"),
        (460, "SETUP"),
        (730, "SCORE"),
        (880, "PRICE"),
        (1055, "R:R"),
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
        d.text((90, ry + 20), "No Stage-2 pullback setups met all filters in this session.", fill=MUTED, font=_font(19, False))
        ry += 82
    else:
        for i, (score, h_lbl, h_col, s) in enumerate(combined):
            row_bg = BG if i % 2 == 0 else (13, 19, 29)
            d.rounded_rectangle((68, ry, W - 68, ry + 54), radius=8, fill=row_bg, outline=BORDER, width=1)
            rk = float(s.get("risk_pct", 0) or 0)
            rw = float(s.get("reward_pct", 0) or 0)
            rr = f"{(rw / rk):.1f}R" if rk > 0 else "-"
            d.text((86, ry + 17), h_lbl, fill=h_col, font=_font(15, True))
            d.text((250, ry + 16), str(s.get("ticker", ""))[:14], fill=TXT, font=_font(18, True))
            d.text((460, ry + 17), str(s.get("setup", ""))[:22], fill=MUTED, font=_font(15, False))
            d.text((730, ry + 16), f"{score:.1f}", fill=AMBER, font=_font(18, True))
            d.text((880, ry + 17), f"Rs {float(s.get('close', 0)):,.1f}", fill=TXT, font=_font(16, False))
            d.text((1055, ry + 17), rr, fill=CYAN, font=_font(16, True))
            ry += 60

    cy_pat = ry + 24
    candles, charts = _candle_and_chart_patterns()
    pw = 342

    # 1. CANDLE PATTERNS WATCH (Confluence, Tweezers Bottom, VCP)
    d.text((68, cy_pat), "CANDLE PATTERNS WATCH", fill=AMBER, font=_font(20, True))
    for idx, (pname, conf_syms, dev_syms) in enumerate(candles[:3]):
        px = 68 + idx * (pw + 19)
        d.rounded_rectangle((px, cy_pat + 34, px + pw, cy_pat + 148), radius=14, fill=BG, outline=BORDER, width=2)
        d.text((px + 18, cy_pat + 46), pname, fill=TXT, font=_font(20, True))
        c_txt = ", ".join(conf_syms[:3]) if conf_syms else "None"
        d_txt = ", ".join(dev_syms[:3]) if dev_syms else "None"
        d.text((px + 18, cy_pat + 80), f"Confirmed: {c_txt}"[:34], fill=GREEN if conf_syms else MUTED, font=_font(14, True))
        d.text((px + 18, cy_pat + 108), f"Developing: {d_txt}"[:34], fill=CYAN if dev_syms else MUTED, font=_font(14, True))

    # 2. CHART & STRATEGIC PATTERNS WATCH
    py = cy_pat + 172
    d.text((68, py), "CHART & STRATEGIC PATTERNS WATCH", fill=PURPLE, font=_font(20, True))
    for idx, (pname, conf_syms, dev_syms) in enumerate(charts[:3]):
        px = 68 + idx * (pw + 19)
        d.rounded_rectangle((px, py + 34, px + pw, py + 148), radius=14, fill=BG, outline=BORDER, width=2)
        d.text((px + 18, py + 46), pname, fill=TXT, font=_font(20, True))
        c_txt = ", ".join(conf_syms[:3]) if conf_syms else "None"
        d_txt = ", ".join(dev_syms[:3]) if dev_syms else "None"
        d.text((px + 18, py + 80), f"Confirmed: {c_txt}"[:34], fill=GREEN if conf_syms else MUTED, font=_font(14, True))
        d.text((px + 18, py + 108), f"Developing: {d_txt}"[:34], fill=CYAN if dev_syms else MUTED, font=_font(14, True))

    by = py + 172
    b_rows, cm = _breadth_rows()
    d.text((68, by), "MARKET PARTICIPATION & MONEY FLOW", fill=GREEN, font=_font(20, True))
    d.rounded_rectangle((68, by + 34, W - 68, by + 190), radius=14, fill=BG, outline=BORDER, width=2)
    n50 = b_rows.get("NIFTY 50", {})
    mid = b_rows.get("MIDCAP", {})
    d.text(
        (92, by + 50),
        f"Nifty 50 > SMA20/50: {n50.get('sma20', 0)}% / {n50.get('sma50', 0)}%    |    Midcap > SMA20: {mid.get('sma20', 0)}%",
        fill=TXT,
        font=_font(18, True),
    )
    d.text((92, by + 84), f"Leaders: {str(cm.get('rising', '-'))[:96]}", fill=GREEN, font=_font(16, False))
    d.text((92, by + 116), f"Flow: {str(cm.get('cap_flow', '-'))[:102]}", fill=CYAN, font=_font(16, False))
    d.text((92, by + 148), f"Watch: {str(cm.get('ready_to_rise', '-'))[:102]}", fill=MUTED, font=_font(16, False))

    cur_y = by + 216

    # 1. INDICES PULSE HEATMAP (Broad Market Indices from breadth.json)
    idx_keys = [k for k in b_rows.keys() if not k.startswith("NIFTY ") or k in ("NIFTY 50", "NIFTY 500", "NIFTY NEXT 50", "NIFTY BANK")]
    if not idx_keys and b_rows:
        idx_keys = list(b_rows.keys())[:7]
    idx_tiles = idx_keys[:7]
    if idx_tiles:
        d.text((68, cur_y), "INDICES PULSE HEATMAP (% ABOVE SMA20 / SMA50)", fill=GREEN, font=_font(20, True))
        cols_i = 7
        gap_i = 10
        tw_i = (W - 136 - gap_i * (cols_i - 1)) // cols_i
        th_i = 74
        for idx, k_name in enumerate(idx_tiles):
            c_i = idx % cols_i
            tx0 = 68 + c_i * (tw_i + gap_i)
            ty0 = cur_y + 34
            m_obj = b_rows.get(k_name, {})
            s20 = int(m_obj.get("sma20", 0) or 0)
            s50 = int(m_obj.get("sma50", 0) or 0)
            if s20 >= 60:
                t_bg, t_bd, t_col = (13, 38, 34), (16, 185, 129), GREEN
            elif s20 >= 45:
                t_bg, t_bd, t_col = (14, 34, 48), (56, 189, 248), CYAN
            elif s20 >= 30:
                t_bg, t_bd, t_col = (42, 34, 18), (251, 191, 36), AMBER
            else:
                t_bg, t_bd, t_col = (42, 18, 26), (244, 63, 94), RED
            d.rounded_rectangle((tx0, ty0, tx0 + tw_i, ty0 + th_i), radius=10, fill=t_bg, outline=t_bd, width=1)
            short_k = k_name.replace("NIFTY ", "")[:11]
            d.text((tx0 + 10, ty0 + 10), short_k, fill=TXT, font=_font(13, True))
            d.text((tx0 + 10, ty0 + 30), f"{s20}%", fill=t_col, font=_font(16, True))
            d.text((tx0 + 10, ty0 + 52), f"50D: {s50}%", fill=MUTED, font=_font(11, False))
        cur_y = cur_y + 34 + th_i + 26

    # 2. SECTOR PULSE HEATMAP (14 NSE Sectoral Indices 21D Return & Rotation Regime)
    sec_tiles = (payload.get("sectors") or [])[:14]
    if sec_tiles:
        d.text((68, cur_y), "SECTOR PULSE HEATMAP (21D RETURN & ROTATION REGIME)", fill=CYAN, font=_font(20, True))
        cols_s = 7
        gap_s = 10
        tw_s = (W - 136 - gap_s * (cols_s - 1)) // cols_s
        th_s = 74
        for idx, sec in enumerate(sec_tiles):
            r_i = idx // cols_s
            c_i = idx % cols_s
            tx0 = 68 + c_i * (tw_s + gap_s)
            ty0 = cur_y + 34 + r_i * (th_s + gap_s)
            reg = str(sec.get("regime", "LAGGING")).upper()
            ret_v = float(sec.get("ret21", 0) or 0)
            if reg == "LEADING":
                t_bg, t_bd, t_col = (13, 38, 34), (16, 185, 129), GREEN
            elif reg == "IMPROVING":
                t_bg, t_bd, t_col = (14, 34, 48), (56, 189, 248), CYAN
            elif reg == "WEAKENING":
                t_bg, t_bd, t_col = (42, 34, 18), (251, 191, 36), AMBER
            else:
                t_bg, t_bd, t_col = (42, 18, 26), (244, 63, 94), RED
            d.rounded_rectangle((tx0, ty0, tx0 + tw_s, ty0 + th_s), radius=10, fill=t_bg, outline=t_bd, width=1)
            sname = str(sec.get("sector", "")).replace("NIFTY ", "")[:11]
            d.text((tx0 + 10, ty0 + 10), sname, fill=TXT, font=_font(13, True))
            d.text((tx0 + 10, ty0 + 30), f"{ret_v:+.1f}%", fill=t_col, font=_font(16, True))
            d.text((tx0 + 10, ty0 + 52), reg[:9], fill=MUTED, font=_font(11, False))
        rows_used = (len(sec_tiles) + cols_s - 1) // cols_s
        final_h = cur_y + 34 + rows_used * (th_s + gap_s) + 74
    else:
        final_h = cur_y + 64

    # Expand canvas if heatmap extends beyond initial H
    if final_h > img.height:
        tall = Image.new("RGB", (W, final_h), BG)
        tall.paste(img, (0, 0))
        img = tall
        d = ImageDraw.Draw(img)

    d.line((68, final_h - 62, W - 68, final_h - 62), fill=BORDER, width=2)
    d.text((68, final_h - 44), "End-of-Day Nifty 500 Scan  |  swingscanner.vercel.app  |  Educational Research Only", fill=MUTED, font=_font(16, False))

    cropped = img.crop((0, 0, W, final_h))
    out_img = Image.new("RGB", (W, final_h), BG)
    out_img.paste(cropped, (0, 0))
    od = ImageDraw.Draw(out_img)
    od.rounded_rectangle((32, 32, W - 32, final_h - 18), radius=24, outline=BORDER, width=2)
    out_img.save(SHEET_PATH)

    # Split cleanly at Breadth section into Slide 1 (Setups & Patterns) + Slide 2 (Breadth & Heatmaps)
    s1_path = os.path.join(SLIDE_DIR, "slide_1_setups.png")
    s2_path = os.path.join(SLIDE_DIR, "slide_2_breadth.png")
    split_y = max(400, by - 16)

    s1_h = split_y + 68
    s1 = Image.new("RGB", (W, s1_h), BG)
    s1.paste(cropped.crop((0, 0, W, split_y)), (0, 0))
    d1 = ImageDraw.Draw(s1)
    d1.line((68, s1_h - 54, W - 68, s1_h - 54), fill=BORDER, width=2)
    d1.text((68, s1_h - 38), "Slide 1/2: Setups & Patterns  |  swingscanner.vercel.app", fill=MUTED, font=_font(16, False))
    d1.rounded_rectangle((32, 32, W - 32, s1_h - 16), radius=24, outline=BORDER, width=2)
    s1.save(s1_path)

    s2_body_h = final_h - split_y
    s2_h = s2_body_h + 110
    s2 = Image.new("RGB", (W, s2_h), BG)
    d2 = ImageDraw.Draw(s2)
    d2.rounded_rectangle((32, 32, W - 32, s2_h - 16), radius=24, fill=CARD, outline=BORDER, width=2)
    d2.rounded_rectangle((32, 32, W - 32, 42), radius=4, fill=GREEN)
    d2.text((68, 60), "SWINGSCANNER  |  BREADTH & HEATMAPS (SLIDE 2/2)", fill=GREEN, font=_font(20, True))
    s2.paste(cropped.crop((0, split_y, W, final_h)), (0, 96))
    d2 = ImageDraw.Draw(s2)
    d2.rounded_rectangle((32, 32, W - 32, s2_h - 16), radius=24, outline=BORDER, width=2)
    s2.save(s2_path)

    return [s1_path, s2_path]
