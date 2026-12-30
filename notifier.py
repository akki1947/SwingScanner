from datetime import datetime, timedelta, timezone
import base64
import html
import json
import os
import re
import requests

SITE_URL = base64.b64decode("aHR0cHM6Ly9zd2luZ3NjYW5uZXIudmVyY2VsLmFwcA==").decode("ascii")
LT, GT = chr(60), chr(62)

def _tag(name: str, attrs: str = "", inner: str = "") -> str:
    head = name + (" " + attrs if attrs else "")
    return LT + head + GT + inner + LT + "/" + name + GT

def _autoload_env() -> None:
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8-sig") as f:
            for line in f:
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    if not os.environ.get(k.strip()):
                        os.environ[k.strip()] = v.strip().strip('"').strip("'")

_autoload_env()

def _esc(val) -> str:
    return html.escape(str(val), quote=True)

def _plural(count: int, word: str = "setup") -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"

def _get_breadth_block(payload: dict) -> dict:
    if payload.get("breadth_summary"):
        return payload["breadth_summary"]
    b_path = os.path.join("public", "breadth.json")
    if os.path.exists(b_path):
        try:
            with open(b_path, "r", encoding="utf-8") as f:
                b = json.load(f)
            return {"rows": b.get("rows", [])[:4], "commentary": b.get("commentary", {})}
        except Exception:
            pass
    return {}

def _get_pattern_summaries() -> list[dict]:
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
        ("Multi-Layer Confluence", os.path.join("public", "confluence.json")),
        ("Tweezers Bottom", os.path.join("public", "tweezer_bottom.json")),
        ("VCP Tightening Pivot", os.path.join("public", "vcp.json")),
        ("Bullish Kumo Breakout", os.path.join("public", "ichimoku_kumo_breakout.json")),
        ("Bullish TK Cross (Strong Buy)", os.path.join("public", "ichimoku_tk_cross.json")),
        ("Kijun-sen Bounce", os.path.join("public", "ichimoku_kijun_bounce.json")),
        ("Golden Cross Pullback", os.path.join("public", "golden_cross_swing.json")),
        ("Fresh Golden Cross", os.path.join("public", "fresh_golden_cross.json")),
            ("Multi-Year Flat Base", os.path.join("public", "multi_year_flat_base.json")),
        ("Multi-Year Ascending Base", os.path.join("public", "multi_year_asc_base.json")),
        ("Decade Cup & Handle", os.path.join("public", "decade_cup_handle.json")),
        ("Small-Cap Turnaround Base", os.path.join("public", "smallcap_turnaround_base.json")),
    )
    rows = []
    for label, path in specs:
        if not os.path.exists(path):
            continue
        try:
            raw = json.loads(open(path, encoding="utf-8").read())
            sm = raw.get("summary", {})
            setups = sorted(raw.get("setups") or [], key=lambda x: float(x.get("signal_score", 0) or 0), reverse=True)
            conf_syms = [str(s.get("ticker", "")).strip() for s in setups if str(s.get("stage", "")).upper() in ("CONFIRMED", "FRESH_BREAKOUT") and s.get("ticker")]
            dev_syms = [str(s.get("ticker", "")).strip() for s in setups if str(s.get("stage", "")).upper() in ("DEVELOPING", "NEAR_BREAKOUT") and s.get("ticker")]
            rows.append({
                "name": label,
                "confirmed": int(sm.get("confirmed", len(conf_syms))),
                "developing": int(sm.get("developing", len(dev_syms))),
                "rejected": int(sm.get("rejected", 0)),
                "conf_tickers": conf_syms,
                "dev_tickers": dev_syms,
            })
        except Exception:
            pass
    return rows

def _get_ipo_buy_signals() -> list[dict]:
    path = os.path.join("public", "ipo_base_data.json")
    if not os.path.exists(path):
        return []
    try:
        raw = json.loads(open(path, "r", encoding="utf-8").read())
        all_ipos = (raw.get("recent_1d") or []) + (raw.get("young_ipos") or [])
        buys = [x for x in all_ipos if str(x.get("action_flag", "")).upper() == "BUY"]
        st_rank = {"BREAKING_OUT": 0, "READY": 1}
        buys.sort(key=lambda x: (st_rank.get(str(x.get("status", "")), 9), int(x.get("calendar_days", 999))))
        return buys
    except Exception:
        return []

def _build_telegram_message(payload: dict) -> str:
    pulse = payload.get("pulse", {})
    status = _esc(pulse.get("status", "N/A"))
    nifty = f"{float(pulse.get('nifty_close', 0)):,.2f}"
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    is_post_mkt = (ist_now.weekday() >= 5) or (ist_now.hour > 15) or (ist_now.hour == 15 and ist_now.minute >= 30)
    updated = _esc(ist_now.strftime("%d %b %Y, %I:%M %p IST") if is_post_mkt else payload.get("updated_ist", ""))
    session = _esc("EOD POST-MARKET" if is_post_mkt else payload.get("session_mode", "EOD FINAL"))
    scanned = int(payload.get("scanned", 0))
    bar = chr(0x2501) * 24
    dot = chr(0x2022)

    lines = [
        _tag("b", "", "SWINGSCANNER  |  EOD BRIEFING"),
        _tag("i", "", f"{updated}  |  {session}"),
        bar,
        _tag("b", "", "Regime:") + f" {status} (Nifty {nifty})  |  " + _tag("b", "", "Universe:") + f" {scanned}",
        "",
        _tag("b", "", "MULTI-HORIZON PULLBACKS (2-15D | 1M | 3M)"),
    ]

    total = 0
    for h_key, label in (("SWING", "2-15D"), ("MONTHLY", "1M"), ("POSITIONAL", "3M")):
        items = payload.get("signals", {}).get(h_key, [])
        total += len(items)
        for s in items[:3]:
            rk = float(s.get("risk_pct", 0) or 0)
            rw = float(s.get("reward_pct", 0) or 0)
            rr = f"{(rw / rk):.1f}R" if rk > 0 else "-"
            lines.append(
                f"  {dot} [{label}] "
                + _tag("code", "", _esc(s["ticker"]))
                + f" ({_esc(s['setup'])})  Score "
                + _tag("b", "", f"{float(s['score']):.1f}")
                + f" | Cmp {float(s['close']):,.1f} ({rr})"
            )

    if total == 0:
        lines.append(f"  {dot} No Stage-2 pullback setups met all filters today.")

    pats = _get_pattern_summaries()
    if pats:
        candle_names = {"Multi-Layer Confluence", "Tweezers Bottom", "VCP Tightening Pivot"}
        c_pats = [p for p in pats if p["name"] in candle_names]
        s_pats = [p for p in pats if p["name"] not in candle_names]

        c_conf = [f"{_esc(p['name'])}: {', '.join(_esc(t) for t in p['conf_tickers'][:3])}" for p in c_pats if p.get("conf_tickers")]
        c_dev = [f"{_esc(p['name'])}: {', '.join(_esc(t) for t in p['dev_tickers'][:3])}" for p in c_pats if p.get("dev_tickers")]
        lines.append("")
        lines.append(_tag("b", "", "CANDLE PATTERNS"))
        lines.append(f"  {dot} " + _tag("b", "", "Confirmed:") + " " + (" | ".join(c_conf) if c_conf else "None today"))
        if c_dev:
            lines.append(f"  {dot} " + _tag("b", "", "Developing:") + " " + " | ".join(c_dev))

        s_conf = [f"{_esc(p['name'])}: {', '.join(_esc(t) for t in p['conf_tickers'][:3])}" for p in s_pats if p.get("conf_tickers")]
        s_dev_sorted = sorted([p for p in s_pats if p.get("dev_tickers")], key=lambda x: len(x["dev_tickers"]), reverse=True)
        s_dev = [f"{_esc(p['name'])}: {', '.join(_esc(t) for t in p['dev_tickers'][:3])}" for p in s_dev_sorted[:3]]
        lines.append("")
        lines.append(_tag("b", "", "CHART & STRATEGIC PATTERNS"))
        lines.append(f"  {dot} " + _tag("b", "", "Confirmed:") + " " + (" | ".join(s_conf) if s_conf else "None today"))
        if s_dev:
            lines.append(f"  {dot} " + _tag("b", "", "Developing:") + " " + " | ".join(s_dev))

    b_info = _get_breadth_block(payload)
    cm = b_info.get("commentary", {})
    rows = {r["index_name"]: r["pct"] for r in b_info.get("rows", [])}
    if rows or cm:
        lines.append("")
        lines.append(_tag("b", "", "MARKET BREADTH PULSE"))
        if "NIFTY 50" in rows and "MIDCAP" in rows:
            n50, mid = rows["NIFTY 50"], rows["MIDCAP"]
            lines.append(
                f"  {dot} Nifty 50 > SMA20/50: "
                + _tag("b", "", f"{n50.get('sma20', 0)}% / {n50.get('sma50', 0)}%")
                + " | Midcap > SMA20: "
                + _tag("b", "", f"{mid.get('sma20', 0)}%")
            )
        if cm.get("rising"):
            lines.append(f"  {dot} Leaders: {_esc(cm.get('rising'))}")

    ipo_buys = _get_ipo_buy_signals()
    if ipo_buys:
        lines.append("")
        lines.append(_tag("b", "", f"POST-IPO BUY SIGNALS ({len(ipo_buys)})"))
        for x in ipo_buys[:4]:
            st_lbl = "BO" if x.get("status") == "BREAKING_OUT" else "READY"
            gain = x.get("issue_gain_pct")
            g_str = f" | {gain:+.1f}% Iss" if gain is not None else ""
            lines.append(
                f"  {dot} "
                + _tag("code", "", _esc(x.get("symbol")))
                + f" [{st_lbl} D{int(x.get('listing_days', 0))}] Cmp {float(x.get('close', 0)):,.1f} | Piv {float(x.get('pivot', 0)):,.1f} | Tgt {float(x.get('target', 0)):,.1f}{_esc(g_str)}"
            )

    footer_line = bar + chr(10) + "  |  ".join((
        _tag("a", f'href="{SITE_URL}/screener"', "Screener"),
        _tag("a", f'href="{SITE_URL}/chart-patterns"', "Patterns"),
        _tag("a", f'href="{SITE_URL}/strategic-scan"', "Strategic"),
        _tag("a", f'href="{SITE_URL}/breadth"', "Breadth"),
        _tag("a", f'href="{SITE_URL}/ipo"', "IPO"),
    ))
    body = chr(10).join(lines)
    max_body = 3500 - len(footer_line)
    if len(body) > max_body:
        body = body[:max_body].rsplit(chr(10), 1)[0]
    return body + chr(10) + footer_line

def _build_email_html(payload: dict, slide_count: int = 2) -> str:
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    is_post_mkt = (ist_now.weekday() >= 5) or (ist_now.hour > 15) or (ist_now.hour == 15 and ist_now.minute >= 30)
    updated = _esc(ist_now.strftime("%d %b %Y, %I:%M %p IST") if is_post_mkt else payload.get("updated_ist", ""))

    imgs = []
    for idx in range(slide_count):
        imgs.append(
            f"<div style='margin:14px 0'><img src='cid:slide{idx}' alt='SwingScanner Briefing Slide {idx + 1}' style='width:100%;height:auto;display:block;border-radius:12px;border:1px solid #1e293b'/></div>"
        )

    ipo_buys = _get_ipo_buy_signals()
    ipo_html = ""
    if ipo_buys:
        ipo_rows = []
        for x in ipo_buys[:6]:
            gain = x.get("issue_gain_pct")
            g_txt = f" ({gain:+.1f}% vs Issue)" if gain is not None else ""
            ipo_rows.append(
                f"<div style='padding:6px 0;border-bottom:1px solid #1e293b;font-size:12px;color:#e2e8f0'>"
                f"<strong style='color:#10b981'>{_esc(x.get('symbol'))}</strong> "
                f"<span style='color:#94a3b8'>[Day {int(x.get('listing_days', 0))} | {_esc(x.get('status'))}]</span> &mdash; "
                f"Close <strong>Rs {float(x.get('close', 0)):,.2f}</strong>{_esc(g_txt)} | "
                f"Pivot <span style='color:#38bdf8'>{float(x.get('pivot', 0)):,.1f}</span> | "
                f"Stop <span style='color:#f43f5e'>{float(x.get('stop', 0)):,.1f}</span> | "
                f"Target <span style='color:#10b981'>{float(x.get('target', 0)):,.1f}</span></div>"
            )
        ipo_html = _tag(
            "div",
            "style='margin:14px 0;padding:12px 14px;background:#0f172a;border:1px solid #1e293b;border-left:3px solid #10b981;border-radius:8px'",
            _tag("div", "style='font-size:11px;font-weight:800;color:#10b981;text-transform:uppercase;letter-spacing:0.06em;margin-bottom:6px'", f"Post-IPO BUY Signals ({len(ipo_buys)} Active)")
            + "".join(ipo_rows)
        )
    footer = _tag("div", "style='margin-top:18px;padding-top:12px;border-top:1px solid #1e293b;font-size:12px;color:#94a3b8;text-align:center'", "  |  ".join((
        _tag("a", f"href='{SITE_URL}/screener' style='color:#38bdf8;text-decoration:none;font-weight:700'", "Swing Screener"),
        _tag("a", f"href='{SITE_URL}/chart-patterns' style='color:#38bdf8;text-decoration:none;font-weight:700'", "Chart Patterns"),
        _tag("a", f"href='{SITE_URL}/strategic-scan' style='color:#38bdf8;text-decoration:none;font-weight:700'", "Strategic Scan"),
        _tag("a", f"href='{SITE_URL}/breadth' style='color:#38bdf8;text-decoration:none;font-weight:700'", "Market Breadth"),
        _tag("a", f"href='{SITE_URL}/ipo' style='color:#10b981;text-decoration:none;font-weight:700'", "IPO Tracker"),
    )))
    card = _tag("div", "style='max-width:760px;margin:0 auto;background:#0b1120;color:#f8fafc;font-family:Segoe UI,Arial,sans-serif;padding:20px;border:1px solid #1e293b;border-radius:12px'", "".join((
        _tag("div", "style='font-size:11px;font-weight:700;color:#38bdf8;text-transform:uppercase;letter-spacing:0.08em'", "SwingScanner Terminal  |  EOD Briefing"),
        _tag("div", "style='font-size:12px;color:#94a3b8;margin-top:4px'", updated),
        ipo_html,
        "".join(imgs),
        footer,
    )))
    return _tag("div", "style='background:#060a12;padding:16px'", card)

def _render_slides_safe(payload: dict) -> list[str]:
    try:
        from carousel_cards import render_carousel
        return [path for path in render_carousel(payload) if os.path.exists(path)][:10]
    except Exception as exc:
        print(f"Notifier [Carousel]: Render skipped | {exc}")
        return []

def send_telegram(payload: dict) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Notifier [Telegram]: Skipped (missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID).")
        return False
    host = base64.b64decode("aHR0cHM6Ly9hcGkudGVsZWdyYW0ub3Jn").decode("ascii")
    msg = _build_telegram_message(payload)
    slides = _render_slides_safe(payload)
    if len(slides) == 1:
        try:
            with open(slides[0], 'rb') as fh:
                resp = requests.post(
                    f'{host}/bot{token}/sendPhoto',
                    data={'chat_id': chat_id, 'caption': msg[:1000], 'parse_mode': 'HTML'},
                    files={'photo': (os.path.basename(slides[0]), fh, 'image/png')},
                    timeout=25,
                )
            print(f'Notifier [Telegram Single Page]: HTTP {resp.status_code} | {resp.text[:180]}')
            if resp.status_code == 200:
                return True
        except Exception as exc:
            print(f'Notifier [Telegram Single Page]: Error | {exc}')
    if len(slides) >= 2:
        handles = []
        try:
            media = []
            files = {}
            for idx, spath in enumerate(slides):
                key = f"slide{idx}"
                fh = open(spath, "rb")
                handles.append(fh)
                files[key] = (os.path.basename(spath), fh, "image/png")
                entry = {"type": "photo", "media": f"attach://{key}"}
                if idx == 0:
                    entry["caption"] = msg[:1000]
                    entry["parse_mode"] = "HTML"
                media.append(entry)
            resp = requests.post(
                f"{host}/bot{token}/sendMediaGroup",
                data={"chat_id": chat_id, "media": json.dumps(media)},
                files=files,
                timeout=30,
            )
            print(f"Notifier [Telegram Carousel]: HTTP {resp.status_code} | slides={len(slides)} | {resp.text[:180]}")
            if resp.status_code == 200:
                return True
        except Exception as exc:
            print(f"Notifier [Telegram Carousel]: Error | {exc}")
        finally:
            for fh in handles:
                fh.close()
    try:
        resp = requests.post(
            f"{host}/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
            timeout=15,
        )
        if resp.status_code == 400:
            plain = html.unescape(re.sub(LT + r"[^" + GT + r"]+" + GT, "", msg))
            resp = requests.post(
                f"{host}/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": plain, "disable_web_page_preview": True},
                timeout=15,
            )
        print(f"Notifier [Telegram]: HTTP {resp.status_code} | {resp.text[:220]}")
        return resp.status_code == 200
    except Exception as exc:
        print(f"Notifier [Telegram]: Error | {exc}")
        return False

def send_resend_email(payload: dict) -> bool:
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    raw_to = os.getenv("ALERT_EMAIL_TO", "").strip()
    recipients = [addr.strip() for addr in raw_to.replace(";", ",").split(",") if addr.strip()]
    from_email = os.getenv("ALERT_EMAIL_FROM", "").strip() or "onboarding@resend.dev"
    if not api_key or not recipients:
        print("Notifier [Resend]: Skipped (missing RESEND_API_KEY or ALERT_EMAIL_TO).")
        return False
    host = base64.b64decode("aHR0cHM6Ly9hcGkucmVzZW5kLmNvbS9lbWFpbHM=").decode("ascii")
    slides = _render_slides_safe(payload)
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    is_post_mkt = (ist_now.weekday() >= 5) or (ist_now.hour > 15) or (ist_now.hour == 15 and ist_now.minute >= 30)
    subj_ts = ist_now.strftime("%d %b %Y, %I:%M %p IST") if is_post_mkt else payload.get("updated_ist", "")
    attachments = [
        {
            "filename": os.path.basename(sp),
            "content": base64.b64encode(open(sp, "rb").read()).decode("ascii"),
            "content_id": f"slide{idx}",
        }
        for idx, sp in enumerate(slides)
    ]
    body = {
        "from": from_email,
        "to": recipients,
        "subject": f"SwingScanner EOD Briefing ({subj_ts}) - {payload.get('pulse', {}).get('status', '')}",
        "html": _build_email_html(payload, len(slides)),
    }
    if attachments:
        body["attachments"] = attachments
    try:
        resp = requests.post(
            host,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=body,
            timeout=25,
        )
        print(f"Notifier [Resend]: HTTP {resp.status_code} | attachments={len(attachments)} | {resp.text[:220]}")
        return resp.status_code in (200, 201)
    except Exception as exc:
        print(f"Notifier [Resend]: Error | {exc}")
        return False

def _is_nse_market_holiday() -> tuple[bool, str]:
    """Detects NSE/BSE exchange holidays & weekends by comparing today IST against ^NSEI latest session bar."""
    if os.getenv("FORCE_NOTIFY", "").strip().lower() in ("1", "true", "yes"):
        return False, ""
    if os.getenv("GITHUB_EVENT_NAME", "").strip() == "workflow_dispatch":
        return False, ""
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    today_str = ist_now.strftime("%Y-%m-%d")
    if ist_now.weekday() >= 5:
        return True, f"Weekend ({ist_now.strftime('%A')}, {today_str})"
    fixed_holidays = {"01-26": "Republic Day", "05-01": "Maharashtra Day", "08-15": "Independence Day", "10-02": "Gandhi Jayanti", "12-25": "Christmas Day"}
    mm_dd = ist_now.strftime("%m-%d")
    if mm_dd in fixed_holidays:
        return True, f"{fixed_holidays[mm_dd]} ({today_str})"
    latest_bar = ""
    sr_path = os.path.join("public", "sector_race.json")
    if os.path.exists(sr_path):
        try:
            sr = json.load(open(sr_path, "r", encoding="utf-8"))
            dates = sr.get("horizons", {}).get("3M", {}).get("dates", [])
            if dates:
                latest_bar = str(dates[-1])[:10]
        except Exception:
            pass
    if not latest_bar:
        bh_path = os.path.join("public", "breadth_history.json")
        if os.path.exists(bh_path):
            try:
                bh = json.load(open(bh_path, "r", encoding="utf-8"))
                if isinstance(bh, list) and bh:
                    latest_bar = str(bh[-1].get("date", ""))[:10]
            except Exception:
                pass
    if latest_bar and latest_bar != today_str:
        return True, f"NSE/BSE Exchange Holiday ({today_str}; last session {latest_bar})"
    return False, ""

def dispatch_alerts(payload: dict) -> None:
    is_hol, reason = _is_nse_market_holiday()
    if is_hol:
        print(f"Notifier [Holiday Guard]: Skipping duplicate alert - {reason}.")
        return
    send_telegram(payload)
    send_resend_email(payload)

if __name__ == "__main__":
    res_path = os.path.join("public", "results.json")
    if os.path.exists(res_path):
        with open(res_path, "r", encoding="utf-8") as f:
            dispatch_alerts(json.load(f))
    else:
        print("Notifier: public/results.json not found.")
