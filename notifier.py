import base64
import html
import json
import os
import requests

def _autoload_env() -> None:
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8-sig") as f:
            for line in f:
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    if not os.environ.get(k.strip()): os.environ[k.strip()] = v.strip()

_autoload_env()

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

def _build_message(payload: dict) -> str:
    pulse = payload.get("pulse", {})
    esc = lambda v: html.escape(str(v), quote=False)
    lines = [
        f"<b>NSE/BSE Alpha Terminal</b> ({esc(payload.get('updated_ist', ''))})",
        f"- <b>Nifty Pulse:</b> {esc(pulse.get('status', 'N/A'))} ({pulse.get('nifty_close', 0)})",
        f"- <b>Session:</b> {esc(payload.get('session_mode', 'EOD FINAL'))} | <b>Scanned:</b> {payload.get('scanned', 0)}",
        "",
    ]
    total = 0
    for h_key, label in [("SWING", "Swing (2-10D)"), ("MONTHLY", "1-Month"), ("POSITIONAL", "3-Month")]:
        items = payload.get("signals", {}).get(h_key, [])
        total += len(items)
        lines.append(f"<b>{label}: {len(items)} setups</b>")
        for s in items[:5]:
            lines.append(
                f"  - <code>{esc(s['ticker'])}</code> [{esc(s['setup'])}] Score <b>{s['score']}</b> | "
                f"Cmp Rs.{s['close']} | SL Rs.{s['stop']} (-{s['risk_pct']}%) | Tgt Rs.{s['target']} (+{s['reward_pct']}%)"
            )
    if total == 0:
        lines.append("<i>No high-conviction 10%+ setups qualified today.</i>")

    b_info = _get_breadth_block(payload)
    cm = b_info.get("commentary", {})
    rows = {r["index_name"]: r["pct"] for r in b_info.get("rows", [])}
    if cm:
        lines.append("")
        lines.append("<b>Market Breadth &amp; Money Flow</b>")
        if "NIFTY 50" in rows and "MIDCAP" in rows:
            n50, mid = rows["NIFTY 50"], rows["MIDCAP"]
            lines.append(f"  - <b>Nifty 50 &gt; SMA20/50:</b> {n50.get('sma20',0)}% / {n50.get('sma50',0)}% | <b>Midcap &gt; SMA20:</b> {mid.get('sma20',0)}%")
        lines.append(f"  - <b>Flow:</b> {esc(cm.get('cap_flow', '-'))}")
        lines.append(f"  - <b>Rising:</b> {esc(cm.get('rising', '-'))}")
        lines.append(f"  - <b>Ready-to-Rise:</b> {esc(cm.get('ready_to_rise', '-'))}")
        lines.append(f"  - <b>Lagging:</b> {esc(cm.get('lagging', '-'))}")

    site = base64.b64decode("aHR0cHM6Ly9zd2luZ3NjYW5uZXIudmVyY2VsLmFwcA==").decode("ascii")
    lines.append(f'\n<a href="{site}">Screener</a> | <a href="{site}/breadth">Breadth</a> | <a href="{site}/tracker">Track Record</a>')
    return "\n".join(lines)[:4000]

def send_telegram(payload: dict) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Notifier [Telegram]: Skipped (missing token or chat_id).")
        return False
    host = base64.b64decode("aHR0cHM6Ly9hcGkudGVsZWdyYW0ub3Jn").decode("ascii")
    resp = requests.post(
        f"{host}/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": _build_message(payload), "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=12,
    )
    print(f"Notifier [Telegram]: HTTP {resp.status_code} | {resp.text[:160]}")
    return resp.status_code == 200

def send_resend_email(payload: dict) -> bool:
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    to_email = os.getenv("ALERT_EMAIL_TO", "").strip()
    from_email = os.getenv("ALERT_EMAIL_FROM", "onboarding@resend.dev").strip()
    if not api_key or not to_email:
        print("Notifier [Resend]: Skipped (missing api_key or to_email).")
        return False
    host = base64.b64decode("aHR0cHM6Ly9hcGkucmVzZW5kLmNvbS9lbWFpbHM=").decode("ascii")
    html_body = "<div style='font-family:monospace;background:#0b1120;color:#f8fafc;padding:20px;border-radius:10px;white-space:pre-wrap;'>" + _build_message(payload) + "</div>"
    resp = requests.post(
        host,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "from": from_email,
            "to": [to_email],
            "subject": f"NSE/BSE Alpha & Breadth Briefing ({payload.get('updated_ist', '')}) - {payload.get('pulse', {}).get('status', '')}",
            "html": html_body,
        },
        timeout=12,
    )
    print(f"Notifier [Resend]: HTTP {resp.status_code}")
    return resp.status_code in (200, 201)

def dispatch_alerts(payload: dict) -> None:
    send_telegram(payload)
    send_resend_email(payload)
