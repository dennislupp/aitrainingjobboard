#!/usr/bin/env python3
"""
Builds the SEO pages from site/jobs.json:
  /mercor-jobs/  /micro1-jobs/  /terac-jobs/
  /is-mercor-legit/  /is-micro1-legit/  /is-terac-legit/  /mercor-interview/
plus the pages in build_extra.py (pay report, countries, professions), sitemap.xml and llms.txt.

Run after refresh_jobs.py:  python3 scripts/build_pages.py
Standard library only. Pages are plain HTML (no JavaScript needed),
so search engines and AI answer engines can read every word.
"""
import datetime as dt
from referral_links import FALLBACK
import html
import json
import os
import statistics
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
DOMAIN = "https://aitrainingjobboard.com"
BRAND = "AI Training Job Board"
REF = {
    **FALLBACK,
    "Micro1": "https://refer.micro1.ai/referral/jobs?referralCode=481479f5-652e-4696-b838-52d965d84bd2&utm_source=referral&utm_medium=share&utm_campaign=job_referral",
}
UNIT = {"hourly": "/hr", "per-task": "/task", "one-time": " one-time", "yearly": "/yr", "monthly": "/mo"}

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def load():
    with open(os.path.join(SITE, "jobs.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    jobs = d["jobs"] if isinstance(d, dict) else d
    updated = d.get("updated") if isinstance(d, dict) else None
    return jobs, updated or dt.date.today().isoformat()


def money(v):
    v = float(v or 0)
    if v >= 1000:
        return f"${v/1000:.0f}k"
    return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


def pay(j):
    if not j.get("lo") and not j.get("hi"):
        return "See listing"
    lo, hi = j.get("lo") or 0, j.get("hi") or 0
    return (money(lo) + (f"–{money(hi)}" if hi > lo else "")) + UNIT.get(j.get("f"), "")


def link(j):
    return j.get("u") or REF.get(j["co"], "/")


def human_date(iso):
    d = dt.date.fromisoformat(iso)
    return d.strftime("%B %-d, %Y")


def stats(jobs):
    hourly = [j for j in jobs if j.get("f") == "hourly" and j.get("hi")]
    tops = [j["hi"] for j in hourly]
    lows = [j["lo"] for j in hourly if j.get("lo")]
    fields = Counter(j["c"] for j in jobs)
    return {
        "n": len(jobs),
        "hourly": len(hourly),
        "min": sorted(lows)[len(lows) // 10] if lows else 0,  # 10th percentile: ignores a few tiny studies
        "max": max(tops) if tops else 0,
        "median": statistics.median(tops) if tops else 0,
        "worldwide": sum(1 for j in jobs if j.get("lk") == "g"),
        "us": sum(1 for j in jobs if j.get("lk") in ("us", "us+")),
        "new": sum(1 for j in jobs if j.get("n")),
        "fields": fields.most_common(),
        "top": sorted(hourly, key=lambda j: -j["hi"])[:15],
        "hiring": sorted([j for j in jobs if j.get("hm")], key=lambda j: -j["hm"])[:10],
        "demand": [j for j in jobs if j.get("hd")],
    }


def field_table(jobs):
    rows = []
    for field, n in Counter(j["c"] for j in jobs).most_common():
        h = [j["hi"] for j in jobs if j["c"] == field and j.get("f") == "hourly" and j.get("hi")]
        rng = f"{money(min(x['lo'] for x in jobs if x['c']==field and x.get('f')=='hourly' and x.get('lo')) if any(x['c']==field and x.get('f')=='hourly' and x.get('lo') for x in jobs) else 0)}–{money(max(h))}/hr" if h else "Per task or one-time"
        med = f"{money(statistics.median(h))}/hr" if h else "–"
        rows.append(f"<tr><td>{e(field)}</td><td>{n}</td><td>{e(rng)}</td><td>{e(med)}</td></tr>")
    return ("<div class=\"scroll\"><table class=\"stack\"><thead><tr><th>Field</th><th>Open roles</th>"
            "<th>Hourly pay range</th><th>Typical top rate</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


def job_table(jobs, show_hires=False):
    rows = []
    for j in jobs:
        extra = ""
        if show_hires and j.get("hm"):
            extra = f" · {j['hm']:,} hired this month"
        direct = link(j) != REF[j['co']]
        label = "Apply" if direct else "Join " + e(j["co"])
        copy = '' if direct else '<button type="button" class="copy-role">Copy title</button> Search it after signup.'
        rows.append(
            f"<tr><td><strong>{e(j['t'])}</strong><span class=\"sub\">{e(j['c'])}{e(extra)}</span>{copy}</td>"
            f"<td class=\"pay\">{e(pay(j))}</td><td>{e(j.get('l') or 'Remote')}</td>"
            f"<td><a class=\"ap\" data-company=\"{e(j['co'])}\" href=\"{e(link(j))}\" rel=\"sponsored noopener\" target=\"_blank\">{label}</a></td></tr>")
    return ("<p class=\"assist\">We may earn a referral reward at no cost to you.</p><div class=\"scroll\"><table class=\"stack jobs\"><thead><tr><th>Role</th><th>Pay</th><th>Who can apply</th>"
            "<th></th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


def faq_html(faqs):
    return "".join(f"<div class=\"qa\"><h3>{e(q)}</h3><p>{a}</p></div>" for q, a in faqs)


def strip_tags(s):
    import re
    return re.sub(r"<[^>]+>", "", s)


ORG = {"@type": "Organization", "@id": f"{DOMAIN}/#org", "name": BRAND, "url": f"{DOMAIN}/",
       "logo": {"@type": "ImageObject", "url": f"{DOMAIN}/logo-512.png", "width": 512, "height": 512}}


def schema(page_url, title, desc, updated, faqs=None, crumbs=None, article=False, itemlist=None, extra_graph=None):
    graph = [
        ORG,
        {"@type": "WebSite", "@id": f"{DOMAIN}/#site", "name": BRAND, "url": f"{DOMAIN}/", "publisher": {"@id": f"{DOMAIN}/#org"}},
        {"@type": "Article" if article else "WebPage", "@id": page_url + "#page", "url": page_url,
         "headline" if article else "name": title, "description": desc, "dateModified": updated,
         "isPartOf": {"@id": f"{DOMAIN}/#site"},
         **({"author": {"@id": f"{DOMAIN}/#org"}, "publisher": {"@id": f"{DOMAIN}/#org"}, "datePublished": "2026-12-19"} if article else {}),
         "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".answer"]}},
    ]
    if crumbs:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]})
    if faqs:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in faqs]})
    if itemlist:
        graph.append({"@type": "ItemList", "name": itemlist[0], "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n} for i, n in enumerate(itemlist[1])]})
    graph += extra_graph or []
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph},
                                                              ensure_ascii=False) + "</script>"


CSS = """:root{color-scheme:light dark;--band:#0b1f4b;--bg:light-dark(#f3f5fa,#070f26);--card:light-dark(#fff,#0f1d42);--ink:light-dark(#0d1530,#e8ecf7);--mute:light-dark(#566080,#9aa6c6);--line:light-dark(#dde2ee,#1f2f5e);--acc:#e0115f;--good:light-dark(#156c32,#7fe0a0);--goodbg:light-dark(#e6f4ea,#0f3320)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.65 "Red Hat Text",system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:"Red Hat Display",system-ui,sans-serif;line-height:1.15;margin:0}
a{color:var(--acc)}
.wrap{max-width:1000px;margin:0 auto;padding:0 20px}
header{background:var(--band);color:#fff}
nav{display:flex;align-items:center;gap:20px;min-height:64px;flex-wrap:wrap}
.logo{font:800 20px "Red Hat Display",sans-serif;color:#fff;text-decoration:none;display:flex;gap:10px;align-items:center}
.logo .mk{flex:none}
nav .links{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap}nav .links a{color:#fff;opacity:.85;text-decoration:none;font-size:15px}
.crumbs{font-size:14px;opacity:.75;padding-top:18px}.crumbs a{color:#fff}
.hero{padding:14px 0 40px}.hero h1{font-size:clamp(30px,5vw,46px);font-weight:800}
.hero p{opacity:.88;margin:14px 0 0;max-width:46em}.upd{font-size:14px;opacity:.75;margin-top:10px}
main{padding:32px 0 56px}
.answer{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--acc);border-radius:12px;padding:18px 22px;margin:0 0 28px;font-size:18px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:12px;margin:0 0 32px}
.stats div{background:var(--band);color:#fff;border-radius:12px;padding:14px 16px;font-size:14px}
.stats strong{display:block;font:800 28px "Red Hat Display",sans-serif;color:#ff4f93}
h2{font-size:clamp(24px,3.5vw,32px);margin:40px 0 12px}h3{font-size:19px;margin:0 0 6px}
p,li{max-width:46em}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:15px}
th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}th{background:var(--bg);font-size:13px;color:var(--mute)}
td.pay{font-weight:700;color:var(--acc);white-space:nowrap}.sub{display:block;font-size:13px;color:var(--mute)}
.ap{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;font-weight:600;border-radius:8px;padding:6px 14px;min-height:36px;line-height:24px}
.qa{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin-bottom:12px}.qa p{margin:0}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:14px}
.box{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px}.box ul{margin:8px 0 0;padding-left:20px}
.pro{border-top:4px solid #22a35a}.con{border-top:4px solid var(--acc)}
.cta{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;font-weight:700;border-radius:10px;padding:12px 22px;margin-top:6px}
.note{font-size:14px;color:var(--mute)}.src li{font-size:15px}
.related{display:flex;flex-wrap:wrap;gap:10px}.related a{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:8px 14px;text-decoration:none;color:var(--ink);font-size:15px}
footer{border-top:1px solid var(--line);padding:24px 0;font-size:14px;color:var(--mute)}footer .wrap{display:flex;gap:16px;flex-wrap:wrap}footer a{color:var(--ink)}
pre,.scroll{overflow-x:auto}
@media(max-width:600px){table{font-size:13px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px}.stack td{display:flow-root;border:0;padding:3px 12px;padding-inline-start:8em;text-align:start}.stack td::before{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--mute)}.stack td:empty{display:none}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}"""

LABELS_JS = """<script>for(const t of document.querySelectorAll('.stack')){const h=[...t.querySelectorAll('thead th')].map(x=>x.textContent);for(const r of t.querySelectorAll('tbody tr'))[...r.cells].forEach((c,i)=>c.dataset.l=h[i]||'')}</script>"""

NAV_LINKS = [("/#jobs", "All jobs"), ("/mercor-jobs/", "Mercor"), ("/micro1-jobs/", "Micro1"),
             ("/terac-jobs/", "Terac"), ("/ai-training-jobs-pay-report/", "Pay report"), ("/mercor-interview/", "Interview guide")]

LOGO = ('<svg class="mk" viewBox="0 0 64 64" width="30" height="30" aria-hidden="true"><rect width="64" height="64" rx="15" fill="#141414"/>'
        '<path d="M15 34 26 45 44 24" fill="none" stroke="#fff" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M51 7c.7 3.4 1.6 4.3 5 5-3.4.7-4.3 1.6-5 5-.7-3.4-1.6-4.3-5-5 3.4-.7 4.3-1.6 5-5z" fill="#ffe27a"/></svg>')
ICONS = ('<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png"><meta name="theme-color" content="#fbf7ef">'
         f'<meta property="og:image" content="{DOMAIN}/og-image.png"><meta property="og:image:width" content="1200">'
         '<meta property="og:image:height" content="630"><meta property="og:image:alt" content="AI Training Job Board: remote AI training jobs, updated daily">'
         '<meta name="twitter:card" content="summary_large_image">')
# Public Telegram channel link, e.g. "https://t.me/yourchannel". Leave empty to hide the link.
TELEGRAM = ""
TG_LINK = f'<a href="{TELEGRAM}" rel="noopener">Telegram job alerts</a>' if TELEGRAM else ""
RELATED = [("/", "All AI training jobs"), ("/ai-training-jobs-pay-report/", "Pay report"), ("/ai-training-jobs-by-country/", "Jobs by country"),
           ("/ai-training-jobs-by-profession/", "Jobs by profession"), ("/mercor-jobs/", "Mercor jobs"), ("/micro1-jobs/", "Micro1 jobs"),
           ("/terac-jobs/", "Terac jobs"), ("/is-mercor-legit/", "Is Mercor legit?"), ("/is-micro1-legit/", "Is Micro1 legit?"),
           ("/is-terac-legit/", "Is Terac legit?"), ("/mercor-interview/", "Mercor interview guide")]


def page(slug, title, desc, h1, intro, updated, body, faqs=None, crumbs=None, article=False, itemlist=None, extra_graph=None):
    url = f"{DOMAIN}/{slug}/"
    crumbs = crumbs or [("Home", f"{DOMAIN}/"), (h1.split(":")[0], url)]
    nav = "".join(f'<a href="{u}">{e(t)}</a>' for u, t in NAV_LINKS)
    crumb_html = " › ".join(f'<a href="{u.replace(DOMAIN, "") or "/"}">{e(n)}</a>' for n, u in crumbs[:-1]) + f" › {e(crumbs[-1][0])}"
    out = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{'article' if article else 'website'}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{BRAND}">
{ICONS}
<style>{CSS}</style>
<link rel="stylesheet" href="/theme.css">
{schema(url, h1, desc, updated, faqs, crumbs, article, itemlist, extra_graph)}
<link rel="stylesheet" href="/growth.css"><script defer src="/growth.js"></script>
</head>
<body>
<header><div class="wrap">
<nav><a class="logo" href="/">{LOGO}{BRAND}</a><div class="links">{nav}</div></nav>
<div class="crumbs">{crumb_html}</div>
<div class="hero"><h1>{e(h1)}</h1><p>{intro}</p><div class="upd">Updated <time datetime="{updated}">{human_date(updated)}</time></div></div>
</div></header>
<main><div class="wrap">
{body}
{('<h2>Frequently asked questions</h2>' + faq_html(faqs)) if faqs else ''}
<h2>Related guides</h2>
<div class="related">{"".join(f'<a href="{u}">{e(t)}</a>' for u, t in RELATED if u != f"/{slug}/")}</div>
<p class="note" style="margin-top:28px">Apply buttons on this page are referral links. If you join a platform through one and do paid work, the platform may pay us a reward. It costs you nothing and doesn't change your pay. {BRAND} is independent and not affiliated with any platform listed. Pay rates are shown as each platform lists them and can change. <a href="/disclosure.html">How we earn</a>.</p>
</div></main>
<footer><div class="wrap"><span>© 2026 {BRAND}</span><a href="/ai-training-jobs-pay-report/">Pay report</a><a href="/ai-training-jobs-by-country/">By country</a><a href="/ai-training-jobs-by-profession/">By profession</a>{TG_LINK}<a href="/about.html">About</a><a href="/disclosure.html">Referral disclosure</a><a href="/privacy.html">Privacy</a></div></footer>
{LABELS_JS}
</body>
</html>
"""
    d = os.path.join(SITE, slug)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(out)
    return url


def platform_page(name, slug, jobs, updated, extra_intro, about_html, apply_note, faqs_extra, sources):
    s = stats(jobs)
    month = dt.date.fromisoformat(updated).strftime("%B %Y")
    fields_txt = ", ".join(f"{f.lower()} ({n})" for f, n in s["fields"][:4])
    title = f"{name} Jobs ({month}): {s['n']} Open Roles, Pay & How to Apply"
    desc = (f"{s['n']} open {name} jobs right now, paying {money(s['min'])}–{money(s['max'])}/hr. "
            f"See every role, pay rate and who can apply, updated daily.")
    answer = (f"<strong>{name} has {s['n']} open roles right now.</strong> Most hourly roles pay from {money(s['min'])} "
              f"up to {money(s['max'])} an hour, with a typical top rate of {money(s['median'])}/hr. "
              f"The most openings are in {fields_txt}. {s['worldwide']} roles are open worldwide "
              f"and {s['new']} were posted in the last week.")
    statbox = (f'<div class="stats"><div><strong>{s["n"]}</strong>open roles</div>'
               f'<div><strong>{money(s["max"])}/hr</strong>highest hourly rate</div>'
               f'<div><strong>{money(s["median"])}/hr</strong>typical top rate</div>'
               f'<div><strong>{s["worldwide"]}</strong>open worldwide</div>'
               f'<div><strong>{s["new"]}</strong>new this week</div></div>')
    body = f'<p class="answer">{answer}</p>{statbox}'
    body += f'<p class="assist">We may earn a referral reward at no cost to you.</p><a class="cta" data-company="{e(name)}" href="{e(REF[name])}" rel="sponsored noopener" target="_blank">Join {name} and apply</a>'
    body += f"<h2>What is {name}?</h2>{about_html}"
    body += f"<h2>How much does {name} pay?</h2><p>Pay depends on the field. These are the ranges {name} lists across its open roles today:</p>{field_table(jobs)}"
    body += f"<h2>Highest-paying {name} jobs right now</h2>{job_table(s['top'])}"
    if s["hiring"]:
        body += (f"<h2>{name} jobs hiring the most people</h2><p>These roles brought on the most people in the past month, "
                 f"based on {name}'s own hiring numbers.</p>{job_table(s['hiring'], show_hires=True)}")
    body += f"<h2>How to apply to {name}</h2>{apply_note}"
    allj = sorted(jobs, key=lambda j: (j["c"], -(j.get("hi") or 0)))
    body += f"<h2>All {s['n']} open {name} jobs</h2><p>Sorted by field, then pay. Use the <a href=\"/#jobs\">job board</a> to filter by location and search.</p>{job_table(allj)}"
    body += "<h2>Sources</h2><ul class=\"src\">" + "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{e(t)}</a></li>' for t, u in sources) + "</ul>"
    faqs = [
        (f"How many {name} jobs are open right now?",
         f"{name} lists {s['n']} open roles as of {human_date(updated)}. {s['new']} of them were posted in the last seven days, and {s['worldwide']} are open to applicants worldwide."),
        (f"How much does {name} pay per hour?",
         f"Most of {name}'s hourly roles currently pay between {money(s['min'])} and {money(s['max'])} an hour. Half of its hourly roles top out at {money(s['median'])}/hr or more. Specialist roles in medicine, law and finance pay the most."),
    ] + faqs_extra
    return page(slug, title, desc, f"{name} Jobs: {s['n']} Open Roles", extra_intro, updated, body, faqs,
                itemlist=(f"Highest-paying {name} jobs", [j["t"] for j in s["top"]]))


def build():
    import build_extra as X
    jobs, updated = load()
    hist = X.track(jobs, updated)
    by = {p: [j for j in jobs if j["co"] == p] for p in ("Mercor", "Micro1", "Terac")}
    sm = stats(by["Mercor"]); s1 = stats(by["Micro1"]); st = stats(by["Terac"])
    urls = []

    # ---------------- Mercor jobs
    urls.append(platform_page(
        "Mercor", "mercor-jobs", by["Mercor"], updated,
        "Every open Mercor role in one list, with pay, who can apply and how many people Mercor hired this month.",
        "<p>Mercor is a San Francisco company that hires experts as contractors to train and test AI models for AI labs. "
        "Doctors, lawyers, engineers, finance professionals, writers and language speakers review AI answers, write test questions "
        "and grade model output. Work is remote and paid by the hour or by the task. In November 2026 Mercor announced a $750 million "
        "funding round at a $20 billion valuation. <a href=\"/is-mercor-legit/\">Is Mercor legit?</a></p>",
        "<ol><li>Create a free Mercor profile and upload your resume.</li><li>Apply to a role that matches your background. "
        "The first role you're accepted to matters, so pick the best-paying one you qualify for.</li>"
        "<li>Complete the AI video interview, about 20 minutes. Read our <a href=\"/mercor-interview/\">Mercor interview guide</a> first.</li>"
        "<li>If you're selected, sign the contract, set up Stripe or Wise payouts and start work.</li></ol>",
        [("Is Mercor legit?", "Yes. Mercor is a real, venture-backed company that pays contractors weekly through Stripe or Wise. "
          "Work isn't guaranteed and projects can end suddenly, so treat it as flexible income. See our full answer: <a href=\"/is-mercor-legit/\">Is Mercor legit?</a>"),
         ("How does Mercor pay?", "Mercor pays contract earnings weekly in US dollars through Stripe or Wise, depending on your country. "
          "The work week ends Friday and payment is sent the following Wednesday. Stripe or Wise converts the money to your local currency."),
         ("Do I need experience to work for Mercor?", "Most Mercor roles want real experience in a field, such as a medical license, a law degree or years as an engineer. "
          "Some generalist and language roles accept people without specialist credentials. AI training experience is not usually required.")],
        [("Mercor help center: earnings and payments", "https://talent.docs.mercor.com/policies/earnings"),
         ("Mercor help center: AI interview", "https://talent.docs.mercor.com/support/ai-interview"),
         ("Mercor public job listings", "https://work.mercor.com/explore")]))

    # ---------------- Micro1 jobs
    urls.append(platform_page(
        "Micro1", "micro1-jobs", by["Micro1"], updated,
        "Every open Micro1 role in one list, with pay ranges, skills and openings. Each Apply button opens the exact job.",
        "<p>Micro1 is a San Francisco-area company that recruits experts to create training data for AI labs and businesses. "
        "Its AI interviewer, Zara, screens applicants, and human recruiters match experts to projects. Roles range from at-home video "
        "recording to physicians, lawyers, engineers and military analysts. Micro1 raised more than $100 million at a $4 billion valuation in 2026. "
        "<a href=\"/is-micro1-legit/\">Is Micro1 legit?</a></p>",
        "<ol><li>Click Apply on the role that fits you. It opens that exact job on Micro1.</li><li>Create your profile and complete the "
        "AI interview with Zara.</li><li>If you're selected, sign your contract and set up payroll.</li><li>Expect about 15–20 hours a week "
        "on most projects, on your own schedule.</li></ol>",
        [("Is Micro1 legit?", "Yes. Micro1 is a funded company that signs experts as contractors and pays them twice a month. "
          "It charges workers no fees. Placement isn't guaranteed after the interview. Full answer: <a href=\"/is-micro1-legit/\">Is Micro1 legit?</a>"),
         ("How does Micro1 pay?", "Micro1 pays twice a month. Pay periods run from the 1st to the 15th and from the 16th to the end of the month, "
          "and payments are processed within about five days after each period ends. Hourly work is tracked with Hubstaff."),
         ("How many hours a week is Micro1 work?", "Micro1 says most projects expect about 15 to 20 hours a week, depending on the client. "
          "Hours are flexible, and you can keep a full-time job.")],
        [("Micro1 help library: payroll policy", "https://library.micro1.ai/working/payroll-policy"),
         ("Micro1 help library: FAQs", "https://library.micro1.ai/working/faqs"),
         ("TechCrunch: Micro1 raises at $500M valuation (2025)", "https://techcrunch.com/2025/09/12/micro1-a-competitor-to-scale-ai-raises-funds-at-500m-valuation/")]))

    # ---------------- Terac jobs
    urls.append(platform_page(
        "Terac", "terac-jobs", by["Terac"], updated,
        "Every open Terac opportunity: paid AI training projects, expert interviews and short research studies.",
        "<p>Terac is a San Francisco expert network that connects verified professionals with paid work from AI labs and research companies. "
        "Opportunities include hourly AI training projects and short paid interviews or surveys, often 15–30 minutes. Terac verifies every "
        "expert's identity, and is backed by investors including Emergence and SignalFire. <a href=\"/is-terac-legit/\">Is Terac legit?</a></p>",
        "<ol><li>Sign up for Terac with LinkedIn, Google or your resume.</li><li>Answer a short screening for the opportunity you want.</li>"
        "<li>Complete the study or task.</li><li>Get paid after your submission is approved, then withdraw your balance.</li></ol>",
        [("Is Terac legit?", "Terac is a real San Francisco company backed by venture investors, and it pays experts after their work is approved. "
          "Short studies pay a fixed amount; projects pay hourly. Full answer: <a href=\"/is-terac-legit/\">Is Terac legit?</a>"),
         ("How does Terac pay?", "Terac pays after your submission is approved. Money goes to your Terac balance, which you withdraw to your bank "
          "or other payout method. Terac verifies your identity before your first withdrawal."),
         ("What kind of work does Terac have?", "Terac has two kinds of work: hourly AI training and evaluation projects for experts, and short "
          "paid research interviews and surveys for professionals and consumers.")],
        [("Terac expert docs", "https://terac.com/docs/experts"), ("Terac opportunities", "https://terac.com/opportunities")]))

    # ---------------- Is Mercor legit?
    mercor_faqs = [
        ("Is Mercor a scam?", "No. Mercor is a real company in San Francisco that has raised large venture rounds and pays contractors weekly. "
         "Scams use its name, though: Mercor never charges you to apply, and real messages come from mercor.com."),
        ("Does Mercor actually pay?", "Yes. Mercor pays contract earnings every week through Stripe or Wise, in US dollars converted to your local currency. "
         "Most contractor reviews say payments arrive on time."),
        ("Why do people complain about Mercor?", "The most common complaints are projects ending without warning, long waits after the interview, "
         "rejections with little feedback, and pay rates that change between projects. These are typical of contract AI training work."),
        ("Is Mercor worth it?", "For people with real expertise it can be very well paid, with many roles over $100 an hour. It works best as flexible "
         "side income, not a replacement for a stable job, because hours depend on project demand."),
    ]
    body = (f'<p class="answer"><strong>Yes, Mercor is legit.</strong> It is a real San Francisco company, valued at $20 billion in November 2026, '
            f'that pays contractors every week through Stripe or Wise. The catch is that work is project-based: you might wait after the interview, '
            f'and projects can end with little notice.</p>'
            f'<div class="stats"><div><strong>{sm["n"]}</strong>open Mercor roles today</div><div><strong>{money(sm["max"])}/hr</strong>top listed rate</div>'
            f'<div><strong>Weekly</strong>pay schedule</div><div><strong>$0</strong>fees to apply</div></div>'
            "<h2>What is Mercor?</h2><p>Mercor hires experts as independent contractors to train and test AI models for AI labs. "
            "You might review AI answers in your field, write hard test questions, or grade model output against a rubric. "
            "It was founded in 2023 and is led by CEO Brendan Foody.</p>"
            "<h2>Who is behind Mercor?</h2><p>Mercor is venture-funded. It raised $350 million at a $10 billion valuation in October 2025, "
            "then announced a $750 million round at a $20 billion valuation in November 2026, with investors including Benchmark and General Catalyst. "
            "Reports put its annualized revenue at about $2 billion by mid-2026.</p>"
            "<h2>How does Mercor pay?</h2><ul><li><strong>Weekly:</strong> the work week ends Friday, and payment is sent the following Wednesday.</li>"
            "<li><strong>Stripe or Wise:</strong> which one you get depends on your country.</li><li><strong>In US dollars,</strong> converted to your local currency at payout.</li>"
            "<li><strong>Hours are tracked</strong> with a time-tracking app while you work.</li></ul>"
            "<div class=\"cols\" style=\"margin-top:24px\"><div class=\"box pro\"><h3>Pros</h3><ul><li>High pay for specialists, often $100+/hr</li>"
            "<li>Weekly payouts</li><li>Remote and flexible hours</li><li>Hundreds of open roles across many fields</li></ul></div>"
            "<div class=\"box con\"><h3>Cons</h3><ul><li>Projects can pause or end suddenly</li><li>Waiting after the interview is common</li>"
            "<li>Pay can differ between projects</li><li>Reported a data breach in March 2026</li></ul></div></div>"
            "<h2>How to avoid Mercor scams</h2><ul><li>Mercor never asks you to pay to apply or to buy equipment.</li>"
            "<li>Apply only through mercor.com or work.mercor.com, not through people messaging you.</li>"
            "<li>Never share passwords or bank logins with anyone claiming to be a recruiter.</li></ul>"
            f"<h2>The verdict</h2><p>Mercor is a legitimate way to earn money with your expertise. Go in expecting flexible, irregular work rather than a steady job. "
            f"<a href=\"/mercor-jobs/\">See all {sm['n']} open Mercor jobs</a> or read the <a href=\"/mercor-interview/\">Mercor interview guide</a>.</p>"
            '<h2>Sources</h2><ul class="src"><li><a href="https://talent.docs.mercor.com/policies/earnings" target="_blank" rel="noopener">Mercor help center: earnings</a></li>'
            '<li><a href="https://techcrunch.com/2025/10/27/mercor-quintuples-valuation-to-10b-with-350m-series-c/" target="_blank" rel="noopener">TechCrunch: Mercor raises $350M at $10B</a></li>'
            '<li><a href="https://dealroom.co/news/171271-mercor-raises-750m-series-d-at-20b-valuation-to-push-into-enterprise-ai" target="_blank" rel="noopener">Dealroom: Mercor $750M Series D at $20B</a></li></ul>')
    urls.append(page("is-mercor-legit", "Is Mercor Legit? Pay, Reviews & Red Flags (2026)",
                     "Is Mercor legit? Yes: it's a $20B company that pays contractors weekly via Stripe or Wise. See how pay works, pros and cons, and how to avoid scams.",
                     "Is Mercor Legit?", "A straight answer, with how Mercor pays, who's behind it, and the downsides to know before you apply.",
                     updated, body, mercor_faqs, article=True))

    # ---------------- Is Micro1 legit?
    m1_faqs = [
        ("Is Micro1 a scam?", "No. Micro1 is a real company that has raised venture funding and pays its contractors twice a month. "
         "It charges workers no fees, so anyone asking you to pay for access or tools is not Micro1."),
        ("Does Micro1 pay on time?", "Micro1 processes payments within about five days after each pay period ends. Pay periods are the 1st to the 15th "
         "and the 16th to the end of the month. US contractors can see payments one business day later."),
        ("What is Zara at Micro1?", "Zara is Micro1's AI interviewer. It runs the screening interview for applicants, and human recruiters then review "
         "profiles and match experts to projects."),
        ("Does passing the Micro1 interview guarantee work?", "No. Passing makes you eligible, but you only start earning once you're matched to a project, "
         "which depends on client demand for your skills."),
    ]
    body = (f'<p class="answer"><strong>Yes, Micro1 is legit.</strong> It is a venture-backed company, valued at $4 billion in 2026, that signs experts as '
            f'contractors and pays them twice a month. It charges no fees. The catch: passing the AI interview doesn\'t guarantee a project.</p>'
            f'<div class="stats"><div><strong>{s1["n"]}</strong>open Micro1 roles today</div><div><strong>{money(s1["max"])}/hr</strong>top listed rate</div>'
            f'<div><strong>2× a month</strong>pay schedule</div><div><strong>15–20 hrs</strong>typical weekly commitment</div></div>'
            "<h2>What is Micro1?</h2><p>Micro1 supplies human-made training data to AI labs and businesses. Experts write tasks, evaluate AI models and record data, "
            "from home video tasks to work for physicians, lawyers and engineers. It was founded in 2022 by CEO Ali Ansari.</p>"
            "<h2>Who is behind Micro1?</h2><p>Micro1 raised a $35 million Series A at a $500 million valuation in September 2025, led by 01 Advisors. "
            "In 2026 it raised more than $100 million at a $4 billion valuation, according to Forbes.</p>"
            "<h2>How does Micro1 pay?</h2><ul><li><strong>Twice a month:</strong> pay periods run 1st–15th and 16th–end of month.</li>"
            "<li><strong>Processed within about 5 days</strong> after each period ends.</li><li><strong>Hourly work is tracked</strong> with Hubstaff; some projects pay per task.</li>"
            "<li><strong>No fees:</strong> required software is provided free.</li></ul>"
            "<div class=\"cols\" style=\"margin-top:24px\"><div class=\"box pro\"><h3>Pros</h3><ul><li>Hundreds of roles, from beginner to expert</li>"
            "<li>Direct links to each job</li><li>Flexible hours; keep your day job</li><li>No fees to join</li></ul></div>"
            "<div class=\"box con\"><h3>Cons</h3><ul><li>Passing the interview doesn't guarantee work</li><li>Pay varies a lot by role and country</li>"
            "<li>Some roles are limited to certain countries</li><li>First payment can take up to about three weeks</li></ul></div></div>"
            f"<h2>The verdict</h2><p>Micro1 is a legitimate platform with a wide range of roles. Apply to roles that closely match your experience to improve your chances. "
            f"<a href=\"/micro1-jobs/\">See all {s1['n']} open Micro1 jobs</a>.</p>"
            '<h2>Sources</h2><ul class="src"><li><a href="https://library.micro1.ai/working/payroll-policy" target="_blank" rel="noopener">Micro1 help library: payroll policy</a></li>'
            '<li><a href="https://library.micro1.ai/working/faqs" target="_blank" rel="noopener">Micro1 help library: FAQs</a></li>'
            '<li><a href="https://techcrunch.com/2025/09/12/micro1-a-competitor-to-scale-ai-raises-funds-at-500m-valuation/" target="_blank" rel="noopener">TechCrunch: Micro1 at $500M valuation</a></li></ul>')
    urls.append(page("is-micro1-legit", "Is Micro1 Legit? Pay, Zara Interview & Red Flags (2026)",
                     "Is Micro1 legit? Yes: a $4B company that pays experts twice a month with no fees. See how pay works, the Zara interview, pros and cons.",
                     "Is Micro1 Legit?", "A straight answer, with how Micro1 pays, who's behind it, and what to know before the Zara interview.",
                     updated, body, m1_faqs, article=True))


    # ---------------- Is Terac legit?
    tr_faqs = [
        ("Is Terac a scam?", "No. Terac is a real San Francisco company backed by venture investors including Emergence and SignalFire. "
         "It pays experts after their work is approved. Real Terac work never requires you to pay anything to join."),
        ("How long does Terac take to pay?", "One-time studies are added to your Terac balance shortly after your submission is approved. "
         "Hourly projects pay on each project's own schedule. Standard bank withdrawals usually arrive in 1 to 3 business days."),
        ("What is the minimum withdrawal on Terac?", "The minimum withdrawal is $12.50, and earnings from several studies add up toward it. "
         "Moving money to your payout balance is free; bank withdrawals can carry a small fee, shown before you confirm."),
        ("Why is my Terac account on hold?", "Terac puts an account on hold when the ID document you used is already linked to another account. "
         "Retrying won't fix it; you need to contact Terac support."),
        ("Can Terac take back a payment?", "Yes. Terac can reverse a payment for one-time work if that submission is later rejected, so follow each study's instructions carefully."),
    ]
    body = (f'<p class="answer"><strong>Yes, Terac is legit.</strong> It is a venture-backed San Francisco expert network that pays people for approved AI training work, '
            f'interviews and surveys. You withdraw to your bank, usually within 1–3 business days. The catch: many studies only accept people who match a specific profile.</p>'
            f'<div class="stats"><div><strong>{st["n"]}</strong>open Terac opportunities today</div><div><strong>{money(st["max"])}/hr</strong>top listed rate</div>'
            f'<div><strong>$12.50</strong>minimum withdrawal</div><div><strong>1–3 days</strong>typical bank arrival</div></div>'
            "<h2>What is Terac?</h2><p>Terac connects verified professionals and consumers with paid work from AI labs and research companies. "
            "It does not run the studies itself; it recruits, screens and pays the people who take part. Work ranges from 15–30 minute paid interviews "
            "and surveys to hourly AI training and evaluation projects.</p>"
            "<h2>Who is behind Terac?</h2><p>Terac was founded by Zac and Jack and is based in San Francisco. It lists Emergence, SignalFire, Audacious and SV Angel "
            "as backers, and names research companies such as Maze, Tegus and Yext as customers. It says it is SOC 2 certified and verifies every participant's identity.</p>"
            "<h2>How does Terac pay?</h2><ul><li><strong>After approval:</strong> one-time studies are added to your Terac balance shortly after your submission is approved.</li>"
            "<li><strong>Hourly projects</strong> pay on each project's own payout schedule.</li>"
            "<li><strong>Withdraw to your bank:</strong> standard withdrawals usually arrive in 1–3 business days. A few countries are paid through Virtual Incentives instead.</li>"
            "<li><strong>Limits:</strong> $12.50 minimum withdrawal, $10,000 maximum per day.</li>"
            "<li><strong>ID check first:</strong> you pass a one-time identity check before your first withdrawal.</li></ul>"
            "<div class=\"cols\" style=\"margin-top:24px\"><div class=\"box pro\"><h3>Pros</h3><ul><li>Short paid studies, often 15–30 minutes</li>"
            "<li>Fast payouts after approval</li><li>Hourly expert projects up to $200+/hr</li><li>Open to many countries</li></ul></div>"
            "<div class=\"box con\"><h3>Cons</h3><ul><li>Many studies have narrow requirements</li><li>Fewer openings than Mercor or Micro1</li>"
            "<li>Payments for rejected work can be reversed</li><li>Small fee on some bank withdrawals</li></ul></div></div>"
            "<h2>How to avoid Terac scams</h2><ul><li>Terac never asks you to pay to join or to unlock work.</li><li>Sign up only at terac.com.</li>"
            "<li>Never share your account or ID documents with anyone else. A reused ID puts accounts on hold.</li></ul>"
            f"<h2>The verdict</h2><p>Terac is a legitimate way to earn from short studies and expert projects. It works best as an add-on to Mercor or Micro1, not your only source of work. "
            f"<a href=\"/terac-jobs/\">See all {st['n']} open Terac opportunities</a>.</p>"
            '<h2>Sources</h2><ul class="src"><li><a href="https://terac.com/docs/experts/policies/payout-policy" target="_blank" rel="noopener">Terac payout policy</a></li>'
            '<li><a href="https://terac.com/docs/experts" target="_blank" rel="noopener">Terac expert docs</a></li>'
            '<li><a href="https://terac.com/brand" target="_blank" rel="noopener">Terac: about the company</a></li></ul>')
    urls.append(page("is-terac-legit", "Is Terac Legit? Pay, Withdrawals & Red Flags (2026)",
                     "Is Terac legit? Yes: a venture-backed expert network that pays for approved studies, with bank withdrawals in 1–3 days. See fees, limits, pros and cons.",
                     "Is Terac Legit?", "A straight answer, with how Terac pays, withdrawal limits and fees, and the downsides to know first.",
                     updated, body, tr_faqs, article=True))

    # ---------------- Mercor interview
    iv_faqs = [
        ("How long is the Mercor AI interview?", "Most Mercor AI interviews take about 20 minutes. Some are shorter or longer depending on the role."),
        ("Can I retake the Mercor interview?", "Yes, up to three times across related applications. Each retake resets your application progress and hiring managers can see your retake count, "
         "so save retakes for technical problems."),
        ("Can I use ChatGPT during the Mercor interview?", "No. Mercor allows grammar and wording checks, but not using AI tools to write your answers, rate model output or evaluate code."),
        ("Is there a practice interview?", "Yes. Mercor offers a free practice interview you can take as many times as you like. Results are never shared with companies."),
        ("What happens after the Mercor interview?", "Mercor notifies you when your application moves to the next stage. There's no fixed timeline, and you can keep applying to other roles meanwhile."),
    ]
    body = ('<p class="answer"><strong>The Mercor interview is a recorded video interview with an AI interviewer that takes about 20 minutes.</strong> '
            'It asks questions about your experience for the role. There is no phone or chat option. You get up to three retakes, and a free practice interview.</p>'
            '<div class="stats"><div><strong>~20 min</strong>typical length</div><div><strong>3</strong>retakes maximum</div>'
            '<div><strong>Unlimited</strong>free practice runs</div><div><strong>Chrome</strong>recommended browser</div></div>'
            "<h2>How the Mercor interview works</h2><ol><li>Apply to a role and upload your resume.</li><li>Start the AI interview from the Application tab. "
            "You don't have to do it right away.</li><li>Pass the setup check: a working microphone is required, and some interviews need screen sharing.</li>"
            "<li>Answer the AI's questions out loud. Some interviews are technical, some test language or reasoning, and some include a whiteboard.</li>"
            "<li>Wait to hear whether you move to the next stage.</li></ol>"
            "<h2>How to pass the Mercor interview</h2><ol><li><strong>Do the practice interview first.</strong> It's free and private.</li>"
            "<li><strong>Know your resume in detail.</strong> Questions dig into your real projects and decisions.</li>"
            "<li><strong>Use a computer and Chrome.</strong> Some interviews won't run on a phone, and Firefox isn't supported.</li>"
            "<li><strong>Set up a quiet room</strong> with stable internet, good light and your face in frame. Headphones help.</li>"
            "<li><strong>Answer clearly and don't go silent.</strong> Long pauses can make the AI interrupt. If it does, say you weren't finished.</li>"
            "<li><strong>Keep pen, paper and a calculator nearby</strong> for numeric roles.</li></ol>"
            "<h2>Mistakes to avoid</h2><ul><li>Using ChatGPT or other AI to write answers. It breaks Mercor's rules.</li>"
            "<li>Wasting retakes. Each one resets your progress and is visible to hiring managers.</li>"
            "<li>Ending too early. A too-short interview doesn't count, and redoing it uses a retake.</li>"
            "<li>Submitting with an old resume. Submitted applications can't be edited.</li></ul>"
            f"<p><a href=\"/mercor-jobs/\">Browse {sm['n']} open Mercor jobs</a>. One finished interview can carry over to other roles that use the same interview.</p>"
            '<h2>Sources</h2><ul class="src"><li><a href="https://talent.docs.mercor.com/how-to/prepare-for-ai-interview" target="_blank" rel="noopener">Mercor: prepare for your AI interview</a></li>'
            '<li><a href="https://talent.docs.mercor.com/support/ai-interview" target="_blank" rel="noopener">Mercor: AI interview FAQ</a></li></ul>')
    urls.append(page("mercor-interview", "Mercor Interview Guide (2026): How the AI Interview Works & How to Pass",
                     "How the Mercor AI interview works: about 20 minutes on video, up to 3 retakes, free practice. Tips to pass on your first try and mistakes to avoid.",
                     "Mercor Interview Guide", "Everything to know about Mercor's AI video interview, from setup to the mistakes that cost people the job.",
                     updated, body, iv_faqs, article=True))

    xurls, xlinks = X.build_extra(jobs, updated, hist)
    urls += xurls
    from growth import features
    urls += features(jobs, updated, page, job_table, link, REF)
    # ---------------- sitemap + llms.txt
    allurls = [f"{DOMAIN}/"] + urls + [f"{DOMAIN}/about.html", f"{DOMAIN}/disclosure.html", f"{DOMAIN}/privacy.html"]
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in allurls:
            fh.write(f"  <url><loc>{u}</loc><lastmod>{updated}</lastmod></url>\n")
        fh.write("</urlset>\n")
    total = len(jobs)
    llms = f"""# {BRAND}

> {BRAND} ({DOMAIN}) is an independent, daily-updated job board for remote AI training work. It lists {total} open roles from Mercor, Micro1 and Terac, with pay rates, fields and eligibility. Last updated {human_date(updated)}.

Key facts (as of {human_date(updated)}):
- Mercor: {sm['n']} open roles; hourly roles pay {money(sm['min'])}–{money(sm['max'])}/hr; pays weekly via Stripe or Wise.
- Micro1: {s1['n']} open roles; hourly roles pay {money(s1['min'])}–{money(s1['max'])}/hr; pays twice a month; AI interviewer named Zara.
- Terac: {st['n']} open opportunities, including short paid studies and hourly AI training projects; pays after approved submissions.
- Apply links are referral links; the site is not affiliated with any platform.

## Pages
- [All AI training jobs]({DOMAIN}/): searchable list of every open role
- [Mercor jobs]({DOMAIN}/mercor-jobs/): all open Mercor roles, pay by field
- [Micro1 jobs]({DOMAIN}/micro1-jobs/): all open Micro1 roles, pay by field
- [Terac jobs]({DOMAIN}/terac-jobs/): all open Terac opportunities
- [Is Mercor legit?]({DOMAIN}/is-mercor-legit/): funding, payments, pros and cons
- [Is Micro1 legit?]({DOMAIN}/is-micro1-legit/): funding, payments, pros and cons
- [Is Terac legit?]({DOMAIN}/is-terac-legit/): payouts, withdrawal limits, pros and cons
- [Mercor interview guide]({DOMAIN}/mercor-interview/): how the AI interview works and how to pass
- [AI training jobs pay report]({DOMAIN}/ai-training-jobs-pay-report/): original daily data on pay by field and platform, with CSV
- [AI training jobs by country]({DOMAIN}/ai-training-jobs-by-country/): {", ".join(c for c, *_ in xlinks["countries"])}
- [AI training jobs by profession]({DOMAIN}/ai-training-jobs-by-profession/): {", ".join(p for p, *_ in xlinks["professions"])}
- [Referral disclosure]({DOMAIN}/disclosure.html)
"""
    with open(os.path.join(SITE, "llms.txt"), "w", encoding="utf-8") as fh:
        fh.write(llms)
    update_home(jobs, updated, by)
    print(f"Built {len(urls)} pages, sitemap ({len(allurls)} URLs) and llms.txt from {total} jobs")


def update_home(jobs, updated, by):
    """Fill the homepage FAQ and structured data with today's numbers."""
    import re
    s_all = stats(jobs)
    best = sorted(((p, stats(js)["max"]) for p, js in by.items()), key=lambda x: -x[1])
    best_txt = ", ".join(f"{p} up to {money(m)}/hr" for p, m in best)
    low = [j for j in jobs if j.get("f") == "hourly" and j.get("hi") and j["c"] in ("Video & Data Collection", "Generalist")]
    low_txt = (f"Generalist and video tasks usually pay {money(min(j['lo'] for j in low if j.get('lo')))}–"
               f"{money(statistics.median([j['hi'] for j in low]))}/hr.") if low else ""
    faqs = [
        ("What are AI training jobs?",
         "AI training jobs are remote contract roles where people use their knowledge to improve AI models. You might rate chatbot answers, "
         "write hard test questions, check facts in your field, or record video and audio data. Companies like Mercor, Micro1 and Terac hire for "
         "this work and pay by the hour or by the task."),
        ("How much do AI training jobs pay?",
         f"Across the {s_all['n']} roles open on this board, most hourly roles pay {money(s_all['min'])} to {money(s_all['max'])} an hour, "
         f"and half top out at {money(s_all['median'])}/hr or more. Doctors, lawyers and finance experts earn the most. {low_txt}"),
        ("Which AI training platform pays the most?",
         f"Today's highest listed hourly rates are {best_txt}. Top rates are for specialists such as physicians and attorneys. "
         "Compare current roles on the <a href=\"/mercor-jobs/\">Mercor</a>, <a href=\"/micro1-jobs/\">Micro1</a> and <a href=\"/terac-jobs/\">Terac</a> pages."),
        ("Do I need experience for AI training jobs?",
         "You don't need AI experience. Most well-paid roles want real experience in a field, like a medical license, a law degree or years as an engineer. "
         f"Generalist, language and video-recording roles accept more people. {s_all['worldwide']} roles on this board are open worldwide."),
        ("Are AI training jobs legit?",
         "Yes, on established platforms. Mercor, Micro1 and Terac are funded companies that pay contractors. Real platforms never charge you to apply. "
         "Read <a href=\"/is-mercor-legit/\">Is Mercor legit?</a>, <a href=\"/is-micro1-legit/\">Is Micro1 legit?</a> and <a href=\"/is-terac-legit/\">Is Terac legit?</a>"),
        ("How do I get hired for AI training jobs?",
         "Create a profile on the platform, apply to roles that match your background, and complete a short AI interview, usually about 20 minutes on video. "
         "Pick the best-paying role you qualify for first. See the <a href=\"/mercor-interview/\">Mercor interview guide</a>."),
    ]
    faq_block = "".join(f'<div class="qa"><h3>{e(q)}</h3><p>{a}</p></div>' for q, a in faqs)
    faq_block += f'<p class="note" style="font-size:14px;color:var(--mute)">Figures from today\'s listings, updated {human_date(updated)}.</p>'
    graph = [
        ORG,
        {"@type": "WebSite", "@id": f"{DOMAIN}/#site", "name": BRAND, "url": f"{DOMAIN}/", "publisher": {"@id": f"{DOMAIN}/#org"},
         "description": "Daily-updated job board for remote AI training jobs from Mercor, Micro1 and Terac."},
        {"@type": "CollectionPage", "@id": f"{DOMAIN}/#page", "url": f"{DOMAIN}/", "name": "AI Training Jobs, Updated Daily",
         "dateModified": updated, "isPartOf": {"@id": f"{DOMAIN}/#site"},
         "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["#faq .qa p"]}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in faqs]},
    ]
    ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False) + "</script>"
    path = os.path.join(SITE, "index.html")
    h = open(path, encoding="utf-8").read()
    h = re.sub(r"<!--FAQ:START-->.*?<!--FAQ:END-->", lambda m: "<!--FAQ:START-->" + faq_block + "<!--FAQ:END-->", h, flags=re.S)
    h = re.sub(r"<!--LD:START-->.*?<!--LD:END-->", lambda m: "<!--LD:START-->" + ld + "<!--LD:END-->", h, flags=re.S)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(h)


if __name__ == "__main__":
    build()
