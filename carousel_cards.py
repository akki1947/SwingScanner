import json
import os
from PIL import Image, ImageDraw, ImageFont

SLIDE_DIR = os.path.join("public", "slides")
SIZE = (1080, 1080)
BG = (11, 16, 23)
PANEL = (18, 25, 35)
LINE = (36, 49, 68)
TXT = (230, 237, 246)
MUTED = (147, 164, 186)
ACCENT = (56, 189, 248)
GREEN = (34, 197, 94)
RED = (239, 68, 68)
AMBER = (245, 158, 11)

def _font(size: int, bold: bool = False):
    candidates = (
        ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        if bold
        else ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def _base_canvas(slide_no: int, total_slides: int):
    img = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((48, 48, 1032, 1032), radius=28, fill=PANEL, outline=LINE, width=3)
    draw.text((92, 92), "SWINGSCANNER", fill=ACCENT, font=_font(28, True))
    draw.text((900, 92), f"{slide_no} / {total_slides}", fill=MUTED, font=_font(26, True))
    draw.line((92, 148, 988, 148), fill=LINE, width=2)
    draw.line((92, 936, 988, 936), fill=LINE, width=2)
    draw.text((92, 958), "End-of-Day Nifty 500 Scan  |  Educational Research Only", fill=MUTED, font=_font(22, False))
    return img, draw

def _pattern_counts() -> list[tuple[str, int, int, int]]:
    specs = (
        ("Darvas Box", os.path.join("public", "darvas_box.json")),
        ("Flat Base", os.path.join("public", "flat_base.json")),
        ("Ascending Triangle", os.path.join("public", "ascending_triangle.json")),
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
    return out

def render_carousel(payload: dict) -> list[str]:
    os.makedirs(SLIDE_DIR, exist_ok=True)
    for old in os.listdir(SLIDE_DIR):
        if old.endswith(".png"):
            os.remove(os.path.join(SLIDE_DIR, old))

    sigs = payload.get("signals", {})
    picked = []
    for h_key, h_label in (("SWING", "SWING 2-10D"), ("MONTHLY", "1-MONTH"), ("POSITIONAL", "3-MONTH")):
        for item in sigs.get(h_key, []):
            picked.append((float(item.get("score", 0) or 0), h_label, item))
    picked.sort(key=lambda row: row[0], reverse=True)
    picked = [(h_label, item) for _, h_label, item in picked[:6]]
    total_slides = 2 + len(picked)
    paths = []

    img, d = _base_canvas(1, total_slides)
    pulse = payload.get("pulse", {})
    d.text((92, 210), "Daily Market &", fill=TXT, font=_font(68, True))
    d.text((92, 290), "Setup Briefing", fill=TXT, font=_font(68, True))
    d.text((92, 392), str(payload.get("updated_ist", "")), fill=MUTED, font=_font(30, False))
    boxes = (
        ("NIFTY REGIME", f"{pulse.get('status', 'N/A')} ({float(pulse.get('nifty_close', 0)):,.0f})", GREEN),
        ("SWING SETUPS", str(len(sigs.get("SWING", []))), ACCENT),
        ("1M / 3M SETUPS", f"{len(sigs.get('MONTHLY', []))} / {len(sigs.get('POSITIONAL', []))}", AMBER),
    )
    for idx, (k, v, col) in enumerate(boxes):
        x0 = 92 + idx * 304
        d.rounded_rectangle((x0, 520, x0 + 284, 710), radius=18, fill=BG, outline=LINE, width=2)
        d.text((x0 + 24, 554), k, fill=MUTED, font=_font(20, True))
        d.text((x0 + 24, 608), v, fill=col, font=_font(32, True))
    d.text((92, 810), "Swipe for top setups and Chart Pattern summary ->", fill=ACCENT, font=_font(28, True))
    p1 = os.path.join(SLIDE_DIR, "slide_01_cover.png")
    img.save(p1)
    paths.append(p1)

    for i, (h_label, s) in enumerate(picked, start=2):
        img, d = _base_canvas(i, total_slides)
        rk = float(s.get("risk_pct", 0) or 0)
        rw = float(s.get("reward_pct", 0) or 0)
        rr = f"{(rw / rk):.1f}R" if rk > 0 else "-"
        d.text((92, 198), f"{h_label}  |  {s.get('setup', '')}", fill=ACCENT, font=_font(26, True))
        d.text((92, 250), str(s.get("ticker", "")), fill=TXT, font=_font(84, True))
        d.text((92, 368), f"Score {float(s.get('score', 0)):.1f}   |   Reward / Risk {rr}", fill=AMBER, font=_font(32, True))
        levels = (
            ("STOP LOSS", f"Rs. {float(s['stop']):,.2f} (-{rk:.2f}%)", RED),
            ("CURRENT PRICE", f"Rs. {float(s['close']):,.2f}", TXT),
            ("TARGET", f"Rs. {float(s['target']):,.2f} (+{rw:.2f}%)", GREEN),
        )
        for j, (lbl, val, col) in enumerate(levels):
            y0 = 468 + j * 118
            d.rounded_rectangle((92, y0, 988, y0 + 96), radius=14, fill=BG, outline=LINE, width=2)
            d.text((124, y0 + 30), lbl, fill=MUTED, font=_font(24, True))
            d.text((520, y0 + 26), val, fill=col, font=_font(30, True))
        span = max(float(s["target"]) - float(s["stop"]), 1e-6)
        pos = max(0.05, min(0.95, (float(s["close"]) - float(s["stop"])) / span))
        d.rounded_rectangle((92, 856, 988, 882), radius=12, fill=LINE)
        cx = int(92 + pos * (988 - 92))
        d.rounded_rectangle((92, 856, cx, 882), radius=12, fill=ACCENT)
        p_i = os.path.join(SLIDE_DIR, f"slide_{i:02d}_{s.get('ticker', 'setup')}.png")
        img.save(p_i)
        paths.append(p_i)

    img, d = _base_canvas(total_slides, total_slides)
    d.text((92, 200), "Chart Patterns & Breadth", fill=TXT, font=_font(52, True))
    y = 320
    for name, conf, dev, rej in _pattern_counts():
        d.rounded_rectangle((92, y, 988, y + 112), radius=16, fill=BG, outline=LINE, width=2)
        d.text((124, y + 36), name, fill=TXT, font=_font(30, True))
        d.text((520, y + 38), f"{conf} Confirmed  |  {dev} Developing  |  {rej} Rejected", fill=ACCENT, font=_font(24, True))
        y += 136
    p_end = os.path.join(SLIDE_DIR, f"slide_{total_slides:02d}_summary.png")
    img.save(p_end)
    paths.append(p_end)
    return paths
