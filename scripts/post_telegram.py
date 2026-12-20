#!/usr/bin/env python3
"""
Posts today's new AI training roles to a Telegram channel.

Needs two settings in GitHub (repo Settings > Secrets and variables > Actions):
  secret   TELEGRAM_BOT_TOKEN  the token @BotFather gives you
  variable TELEGRAM_CHAT_ID    your channel, e.g. @aitrainingjobs (the bot must be an admin)
Does nothing if either is missing. Standard library only.
"""
import html
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_pages as B  # noqa: E402

MAX_ROLES = 6


def main():
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("Telegram not set up; skipping.")
        return 0
    jobs, updated = B.load()
    new = [j for j in jobs if j.get("fs") == updated]
    if not new:
        print("No new roles today; nothing posted.")
        return 0
    rank = lambda j: (j.get("hi") or 0) if j.get("f") == "hourly" else 20
    top = sorted(new, key=lambda j: -rank(j))[:MAX_ROLES]
    esc = lambda s: html.escape(str(s), quote=False)
    day = B.human_date(updated).rsplit(",", 1)[0]
    lines = [f"<b>🆕 {len(new)} new AI training job{'s' if len(new) != 1 else ''} today ({day})</b>", ""]
    for j in top:
        where = "Open worldwide" if j.get("lk") == "g" else (j.get("l") or "Remote")
        lines += [f"<b>{esc(j['t'])}</b> · {esc(j['co'])}",
                  f"💰 {esc(B.pay(j))} · 🌍 {esc(where)}",
                  f'👉 <a href="{html.escape(B.link(j))}">Apply on {esc(j["co"])}</a>', ""]
    more = len(new) - len(top)
    lines.append(f'{"+" + str(more) + " more new roles. " if more > 0 else ""}'
                 f'<a href="{B.DOMAIN}/?new=1#jobs">See all new roles</a> · <a href="{B.DOMAIN}/ai-training-jobs-pay-report/">Pay report</a>')
    lines.append("<i>Apply links are referral links.</i>")
    body = urllib.parse.urlencode({"chat_id": chat, "text": "\n".join(lines), "parse_mode": "HTML",
                                   "disable_web_page_preview": "true"}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body)
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if not res.get("ok"):
        print("Telegram error:", res.get("description"), file=sys.stderr)
        return 1
    print(f"Posted {len(top)} of {len(new)} new roles to Telegram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
