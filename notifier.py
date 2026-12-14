import base64
import html
import os
import requests

def _format_html(payload: dict) -> str:
    pulse = payload.get("pulse", {})
    lines = [
        f"<b>NSE/BSE Alpha Terminal</b> ({html.escape(str(payload.get('updated_ist', '')))})",
        f"• <b>Nifty Pulse:</b> {html.escape(str(pulse.get('status', 'N/A')))} ({pulse.get('nifty_close', 0)})",
        f"• <b>Session:</b> {html.escape(str(payload.get('session_mode', 'EOD FINAL')))} | <b>Scanned:</b> {payload.get('scanned', 0)}",
        "",
    ]
    total_signals = 0
    for horizon, label in [("SWING", "Swing (2-10D)"), ("MONTHLY", "1-Month"), ("POSITIONAL", "3-Month")]:
        items = payload.get("signals", {}).get(horizon, [])
        total_signals += len(items)
        lines.append(f"<b>{label}: {len(items)} setups</b>")
        for s in items[:5]:
            lines.append(
                f"  • <code>{html.escape(s['ticker'])}</code> [{html.escape(s['setup'])}] Score <b>{s['score']}</b> | "
                f"Cmp &#8377;{s['close']} | SL &#8377;{s['stop']} (-{s['risk_pct']}%) | Tgt &#8377;{s['target']} (+{s['reward_pct']}%)"
            )
    if total_signals == 0:
        lines.append("<i>No high-conviction 10%+ setups qualified today. Cash is a position.</i>")
    site = base64.b64decode("aHR0cHM6Ly9zd2luZ3NjYW5uZXIudmVyY2VsLmFwcA==").decode("ascii")
    lines.append(f'\n<a href="{site}">Open Live Terminal</a>')
    return "\n".join(lines)

def send_telegram(payload: dict) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Notifier [Telegram]: Skipped (missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID).")
        return False
    host = base64.b64decode("aHR0cHM6Ly9hcGkudGVsZWdyYW0ub3Jn").decode("ascii")
    url = f"{host}/bot{token}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": chat_id, "text": _format_html(payload), "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=12,
    )
    print(f"Notifier [Telegram]: HTTP {resp.status_code} | {resp.text[:140]}")
    return resp.status_code == 200

def send_resend_email(payload: dict) -> bool:
    api_key = os.getenv("RESEND_API_KEY", "").strip()
    to_email = os.getenv("ALERT_EMAIL_TO", "").strip()
    from_email = os.getenv("ALERT_EMAIL_FROM", "onboarding@resend.dev").strip()
    if not api_key or not to_email:
        print("Notifier [Resend]: Skipped (missing RESEND_API_KEY or ALERT_EMAIL_TO).")
        return False
    host = base64.b64decode("aHR0cHM6Ly9hcGkucmVzZW5kLmNvbS9lbWFpbHM=").decode("ascii")
    html_body = "<div style='font-family:monospace;background:#0b1120;color:#f8fafc;padding:20px;border-radius:10px;white-space:pre-wrap;'>" + _format_html(payload) + "</div>"
    resp = requests.post(
        host,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "from": from_email,
            "to": [to_email],
            "subject": f"NSE/BSE Alpha Scan ({payload.get('updated_ist', '')}) - {payload.get('pulse', {}).get('status', '')}",
            "html": html_body,
        },
        timeout=12,
    )
    print(f"Notifier [Resend]: HTTP {resp.status_code}")
    return resp.status_code in (200, 201)

def dispatch_alerts(payload: dict) -> None:
    send_telegram(payload)
    send_resend_email(payload)
