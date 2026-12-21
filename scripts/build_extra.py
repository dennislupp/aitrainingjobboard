#!/usr/bin/env python3
"""
Extra pages built from site/jobs.json, called by build_pages.py:
  - tracking: first-seen date per job (data/seen.json) and a daily snapshot (data/history.json)
  - /ai-training-jobs-pay-report/  (with report.csv)
  - /ai-training-jobs-in-<country>/ and the /ai-training-jobs-by-country/ hub
  - /ai-training-jobs-for-<profession>/ and the /ai-training-jobs-by-profession/ hub
Standard library only.
"""
import csv
import datetime as dt
import io
import json
import os
import re
import statistics
from collections import Counter

import build_pages as B

e, money, pay, link = B.e, B.money, B.pay, B.link
DOMAIN, SITE = B.DOMAIN, B.SITE
DATA = os.path.join(B.ROOT, "data")


# ------------------------------------------------------------- tracking ----
def job_key(j):
    if j.get("rid"):
        return f"{j['co']}|id:{j['rid']}"
    return f"{j['co']}|{j.get('u') or j['t']}|{j.get('l') or ''}"


def track(jobs, updated):
    """Give every job an `fs` (first seen) date and record today's snapshot."""
    os.makedirs(DATA, exist_ok=True)
    seen_path = os.path.join(DATA, "seen.json")
    first_run = not os.path.exists(seen_path)
    seen = {} if first_run else json.load(open(seen_path, encoding="utf-8"))
    for j in jobs:
        k = job_key(j)
        if k not in seen:
            # On the very first run we only know the posting date.
            seen[k] = j.get("fs") or (min(j.get("p") or updated, updated) if first_run else updated)
        j["fs"] = seen[k]
    live = {job_key(j) for j in jobs}
    cutoff = (dt.date.fromisoformat(updated) - dt.timedelta(days=60)).isoformat()
    seen = {k: v for k, v in seen.items() if k in live or v >= cutoff}  # forget long-closed jobs
    json.dump(seen, open(seen_path, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)

    # rewrite jobs.json with fs so the homepage can show "New today"
    p = os.path.join(SITE, "jobs.json")
    d = json.load(open(p, encoding="utf-8"))
    d = d if isinstance(d, dict) else {"updated": updated, "jobs": d}
    d["jobs"] = jobs
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    hist_path = os.path.join(DATA, "history.json")
    hist = json.load(open(hist_path, encoding="utf-8")) if os.path.exists(hist_path) else []
    hourly = [j for j in jobs if j.get("f") == "hourly" and j.get("hi")]
    fields = {}
    for f, n in Counter(j["c"] for j in jobs).items():
        h = [j["hi"] for j in hourly if j["c"] == f]
        fields[f] = {"n": n, "med": statistics.median(h) if h else None}
    snap = {"date": updated, "n": len(jobs), "by": dict(Counter(j["co"] for j in jobs)),
            "new": sum(1 for j in jobs if j["fs"] == updated),
            "med": statistics.median([j["hi"] for j in hourly]) if hourly else None, "fields": fields}
    hist = [h for h in hist if h["date"] != updated] + [snap]
    hist = sorted(hist, key=lambda h: h["date"])[-400:]
    json.dump(hist, open(hist_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return hist


# -------------------------------------------------------------- helpers ----
def hourly(js):
    return [j for j in js if j.get("f") == "hourly" and j.get("hi")]


def summary(js):
    h = hourly(js)
    lows = sorted(j["lo"] for j in h if j.get("lo"))
    return {
        "n": len(js), "min": lows[len(lows) // 10] if lows else 0,
        "max": max((j["hi"] for j in h), default=0),
        "med": statistics.median([j["hi"] for j in h]) if h else 0,
        "ww": sum(1 for j in js if j.get("lk") == "g"),
        "by": Counter(j["co"] for j in js),
        "fields": Counter(j["c"] for j in js).most_common(),
    }


def by_pay(js):
    return sorted(js, key=lambda j: (-(j.get("hi") or 0) if j.get("f") == "hourly" else 0, j["t"]))


def plat_txt(by):
    parts = [f"{p} ({n})" for p, n in by.most_common()]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def statbox(items):
    return '<div class="stats">' + "".join(f"<div><strong>{e(v)}</strong>{e(k)}</div>" for v, k in items) + "</div>"


def cta(href, text):
    return f'<a class="cta" href="{href}">{e(text)}</a>'


# ------------------------------------------------------------ countries ----
COUNTRIES = [
    # slug, display name, ISO3, language regex for local-language roles
    ("in-the-us", "the US", "USA", None),
    ("in-the-uk", "the UK", "GBR", r"British|UK English"),
    ("in-canada", "Canada", "CAN", r"French|Canadian|Qu[eé]b"),
    ("in-india", "India", "IND", r"Hindi|Tamil|Telugu|Bengali|Marathi|Gujarati|Kannada|Malayalam|Punjabi|Urdu|\bIndian\b"),
    ("in-the-philippines", "the Philippines", "PHL", r"Tagalog|Filipino|Cebuano|Philippin"),
    ("in-nigeria", "Nigeria", "NGA", r"Yoruba|Igbo|Hausa|Nigeria|Pidgin"),
    ("in-kenya", "Kenya", "KEN", r"Swahili|Kenya"),
    ("in-pakistan", "Pakistan", "PAK", r"Urdu|Pakistan"),
    ("in-brazil", "Brazil", "BRA", r"Portuguese|Brazil|Gravador"),
    ("in-south-africa", "South Africa", "ZAF", r"Afrikaans|Zulu|Xhosa|South Africa"),
]
LABEL_CODES = {"Brazil": ["BRA"], "Brazil (Portuguese)": ["BRA"], "Germany": ["DEU"],
               "Latin America": ["BRA", "MEX", "ARG", "COL", "CHL", "PER"]}
ISO3 = re.compile(r"\b[A-Z]{3}\b")


def codes_for(j):
    if j.get("e"):
        return set(j["e"])
    if j.get("l") in LABEL_CODES:
        return set(LABEL_CODES[j["l"]])
    if j.get("lk") in ("us", "us+"):
        return {"USA"} | set(ISO3.findall(j.get("l") or ""))
    return set(ISO3.findall(j.get("l") or ""))


def open_to(j, code):
    return j.get("lk") == "g" or code in codes_for(j)


def country_page(slug, name, code, lang, jobs, updated):
    el = [j for j in jobs if open_to(j, code)]
    spec = [j for j in el if j.get("lk") != "g"]
    local = [j for j in el if lang and re.search(lang, j["t"] + " " + (j.get("d") or ""), re.I)] if lang else []
    s = summary(el)
    cap = name[0].upper() + name[1:]
    fields_txt = ", ".join(f"{f.lower()} ({n})" for f, n in s["fields"][:3])
    board = "/?where=us#jobs" if code == "USA" else "/?where=g#jobs"
    title = f"AI Training Jobs in {cap} ({dt.date.fromisoformat(updated):%B %Y}): {s['n']} Remote Roles & Pay"
    desc = (f"{s['n']} remote AI training jobs open to people in {name}, paying up to {money(s['max'])}/hr. "
            f"Mercor, Micro1 and Terac roles you can apply to from {name}, updated daily.")
    if code == "USA":
        who = f"{len(spec)} are for US-based workers and {s['ww']} are open worldwide."
    else:
        who = (f"{s['ww']} are open worldwide and {len(spec)} specifically {'lists' if len(spec) == 1 else 'list'} {name}." if spec
               else f"All of them are open worldwide.")
    answer = (f"<strong>{s['n']} AI training jobs are open to people in {name} right now.</strong> {who} "
              f"Hourly roles pay from {money(s['min'])} up to {money(s['max'])} an hour, with a typical top rate of "
              f"{money(s['med'])}/hr. The most openings are in {fields_txt}.")
    body = f'<p class="answer">{answer}</p>'
    body += statbox([(s["n"], "roles open to you"), (f"{money(s['max'])}/hr", "highest hourly rate"),
                     (f"{money(s['med'])}/hr", "typical top rate"), (len(spec) if code != "USA" else s["ww"],
                     f"list {name}" if code != "USA" else "also open worldwide")])
    body += cta(board, f"Browse every role open in {cap}")
    if spec and code != "USA":
        body += (f"<h2>AI training jobs that specifically list {name}</h2><p>These roles are limited to a short list "
                 f"of countries that includes {name}, so fewer people compete for them.</p>{B.job_table(by_pay(spec))}")
    if code == "USA":
        us = by_pay([j for j in el if j.get("lk") in ("us", "us+")])
        body += (f"<h2>AI training jobs for US-based workers</h2><p>{len(us)} roles are only open to people in the US "
                 f"(or a short list of countries that includes it). The highest-paying are below.</p>{B.job_table(us[:30])}")
    if local:
        body += (f"<h2>Language roles for speakers in {name}</h2><p>These roles ask for a language spoken in {name}. "
                 f"Native speakers are often the people these projects need most.</p>{B.job_table(by_pay(local)[:30])}")
    top = by_pay(hourly(el))[:20]
    body += f"<h2>Highest-paying AI training jobs open in {name}</h2>{B.job_table(top)}"
    body += f"<h2>AI training pay by field for people in {name}</h2>{B.field_table(el)}"
    body += (f"<h2>How you get paid from {name}</h2><ul>"
             "<li><strong>Mercor</strong> pays weekly in US dollars through Stripe or Wise, depending on your country. "
             f"Check that one of them works in {name} before you apply.</li>"
             "<li><strong>Micro1</strong> pays contractors twice a month.</li>"
             "<li><strong>Terac</strong> adds approved work to your balance. You can withdraw from $12.50 by bank transfer, "
             "which usually takes 1–3 business days, and some countries are paid through Virtual Incentives instead.</li></ul>"
             "<p>You work as an independent contractor, so taxes usually aren't taken out for you. "
             f"Report the income under {name}'s tax rules.</p>")
    body += ("<h2>Tips for applying from " + e(name) + "</h2><ul>"
             f"<li>Apply first to roles that list {name}. Worldwide roles get far more applicants.</li>"
             "<li>Platforms check your ID and location when you sign up, so use your real details. A role counts as open worldwide "
             "here when its listing doesn't limit countries, and the platform confirms you're eligible when you apply.</li>"
             "<li>You'll need a computer, a webcam and stable internet for the AI video interview. "
             "Read the <a href=\"/mercor-interview/\">Mercor interview guide</a>.</li>"
             "<li>Real platforms never charge you to apply or to get work.</li></ul>")
    faqs = [
        (f"Can I do AI training jobs from {name}?",
         f"Yes. {s['n']} roles on this board are open to people in {name} today. {who}"),
        (f"How much do AI training jobs pay in {name}?",
         f"The roles open to people in {name} pay up to {money(s['max'])} an hour, with a typical top rate of {money(s['med'])}/hr. "
         "Pay is set in US dollars and is the same wherever you live. Specialists such as doctors, lawyers and engineers earn the most."),
        (f"Which AI training platforms hire in {name}?",
         f"Today's open roles for people in {name} come from {plat_txt(s['by'])}."),
        (f"How do I get paid for AI training work in {name}?",
         "Mercor pays weekly through Stripe or Wise, Micro1 pays twice a month, and Terac pays approved work to your balance, "
         "which you withdraw by bank transfer. Check which payment method works in your country before you start."),
    ]
    crumbs = [("Home", f"{DOMAIN}/"), ("AI training jobs by country", f"{DOMAIN}/ai-training-jobs-by-country/"),
              (f"AI training jobs in {cap}", f"{DOMAIN}/ai-training-jobs-{slug}/")]
    intro = f"Remote AI training jobs you can apply to from {name}, with pay rates and who can apply. Updated every day."
    url = B.page(f"ai-training-jobs-{slug}", title, desc, f"AI Training Jobs in {cap}", intro, updated, body, faqs, crumbs,
                 itemlist=(f"Highest-paying AI training jobs in {cap}", [j["t"] for j in top[:10]]))
    return url, (cap, s["n"], s["max"])


# ---------------------------------------------------------- professions ----
DOCTOR = (r"physician|doctor|\bMD\b|surgeon|attending|fellow|resident|psychiatr|pediatric|cardio|radiolog|dermatolog|oncolog|"
          r"anesthes|emergency medicine|internal medicine|family medicine|ophthalm|neurolog|patholog|urolog|obstetric|gynecolog|"
          r"gastro|endocrin|nephrolog|pulmon|rheumat|hospitalist|palliative")
PROFESSIONS = [
    dict(slug="nurses", plural="nurses", one="nurse", h1="AI Training Jobs for Nurses",
         match=lambda j: re.search(r"\bnurs|\bRN\b|\bLPN\b|nurse practitioner|clinical documentation", j["t"], re.I),
         also=lambda j: j["c"] == "Healthcare" and not re.search(DOCTOR, j["t"], re.I),
         also_title="Other healthcare roles open to clinicians",
         work="Nurses review AI answers to clinical questions, write realistic patient cases, and check care plans, triage advice "
              "and medical notes for accuracy and safety. Your bedside judgment is exactly what these models lack.",
         need="Most nursing roles ask for an active RN, LPN or NP license and a few years of clinical experience."),
    dict(slug="doctors", plural="doctors", one="doctor", h1="AI Training Jobs for Doctors",
         match=lambda j: j["c"] == "Healthcare" and re.search(DOCTOR, j["t"], re.I),
         also=lambda j: j["c"] == "Healthcare", also_title="Other healthcare roles",
         work="Physicians write hard clinical questions, grade AI diagnoses and treatment plans, and explain where a model's "
              "reasoning goes wrong. Many projects are organized by specialty, from oncology to psychiatry.",
         need="Expect to need an MD or DO, board certification or residency in the specialty, and current or recent practice."),
    dict(slug="lawyers", plural="lawyers", one="lawyer", h1="AI Training Jobs for Lawyers",
         match=lambda j: j["c"] == "Legal", also=None, also_title="",
         work="Lawyers write legal research questions, grade AI-drafted memos, contracts and case analysis, and flag wrong "
              "citations or bad reasoning. Projects often target one practice area or jurisdiction.",
         need="Most roles want a JD and bar admission, often with a few years of practice in a named area of law."),
    dict(slug="software-engineers", plural="software engineers", one="software engineer", h1="AI Training Jobs for Software Engineers",
         match=lambda j: j["c"] == "Software" or re.search(r"software engineer|developer|programm", j["t"], re.I),
         also=lambda j: j["c"] == "Data", also_title="Data and machine learning roles",
         work="Engineers write and review code for AI coding models, build tricky programming tasks, grade agents that work in "
              "real repositories, and explain bugs in AI-written code.",
         need="Roles usually want several years of professional experience in the named languages or stack. Some ask for open-source work."),
    dict(slug="teachers", plural="teachers", one="teacher", h1="AI Training Jobs for Teachers",
         match=lambda j: re.search(r"teacher|educat|tutor|instructor|professor|curriculum|pedagog|academic|literature", j["t"], re.I),
         also=lambda j: j["c"] in ("Generalist", "Creative") or re.search(r"writ|edit|grad", j["t"], re.I),
         also_title="Writing and generalist roles that suit teachers",
         work="Teachers grade AI explanations, write questions that test real understanding, and check that answers are accurate "
              "and right for the learner's level. Subject experts are paid more.",
         need="A degree and classroom or tutoring experience help. Subject roles often want a graduate degree in that subject."),
    dict(slug="accountants", plural="accountants and finance professionals", one="accountant", h1="AI Training Jobs for Accountants and Finance Pros",
         match=lambda j: j["c"] == "Finance" or re.search(r"account|\bCPA\b|\btax\b|audit|bookkeep", j["t"], re.I),
         also=lambda j: j["c"] == "Business", also_title="Business and consulting roles",
         work="Accountants and analysts build financial models, check AI tax and audit answers, and write realistic finance tasks "
              "like valuations, reconciliations and filings for models to solve.",
         need="Many roles ask for a CPA, CFA or ACCA, or years in banking, audit, tax or corporate finance."),
    dict(slug="writers", plural="writers", one="writer", h1="AI Training Jobs for Writers",
         match=lambda j: j["c"] == "Creative" or re.search(r"writer|writing|editor|copy|journalis|author|screenwrit|poet", j["t"], re.I),
         also=lambda j: j["c"] == "Generalist", also_title="Generalist roles",
         work="Writers rate and rewrite AI responses, write prompts and model answers, and judge tone, clarity and style. "
              "Some projects focus on fiction, journalism or marketing copy.",
         need="A portfolio or published work helps. Some roles want a degree in English, journalism or a related field."),
    dict(slug="translators", plural="translators and bilingual speakers", one="translator", h1="AI Training Jobs for Translators and Bilingual Speakers",
         match=lambda j: j["c"] == "Languages & Audio" or re.search(r"\btranslat(?!ional)|interpret(?!ab)|bilingual|linguist|native speaker", j["t"], re.I),
         also=None, also_title="",
         work="Bilingual speakers translate and review AI output, rate fluency in their language, record speech and check "
              "that answers sound natural to native speakers.",
         need="Native or near-native fluency is the main requirement. Translation credentials or linguistics degrees pay more."),
]


def profession_page(p, jobs, updated):
    main = [j for j in jobs if p["match"](j)]
    ids = {id(j) for j in main}
    also = [j for j in jobs if p["also"] and id(j) not in ids and p["also"](j)] if p["also"] else []
    s = summary(main)
    month = dt.date.fromisoformat(updated).strftime("%B %Y")
    title = f"{p['h1']} ({month}): {s['n']} Remote Roles, Pay & How to Apply"
    desc = (f"{s['n']} remote AI training jobs for {p['plural']}, paying up to {money(s['max'])}/hr. "
            f"See pay, who can apply and how to get hired. Updated daily.")
    answer = (f"<strong>{s['n']} AI training jobs for {p['plural']} are open right now.</strong> "
              + (f"Hourly roles pay from {money(s['min'])} up to {money(s['max'])} an hour, with a typical top rate of {money(s['med'])}/hr. "
                 if s["max"] else "")
              + f"Roles come from {plat_txt(s['by'])}. {s['ww']} of them are open worldwide.")
    body = f'<p class="answer">{answer}</p>'
    body += statbox([(s["n"], "open roles"), (f"{money(s['max'])}/hr" if s["max"] else "Varies", "highest hourly rate"),
                     (f"{money(s['med'])}/hr" if s["med"] else "Varies", "typical top rate"), (s["ww"], "open worldwide")])
    body += cta("/#match", "Find your best-paying match")
    body += f"<h2>What AI training work looks like for {p['plural']}</h2><p>{e(p['work'])}</p>"
    body += f"<h2>What you need</h2><p>{e(p['need'])} You don't need any AI experience.</p>"
    top = by_pay(hourly(main))[:15]
    if top:
        body += f"<h2>Highest-paying AI training jobs for {p['plural']}</h2>{B.job_table(top)}"
    hiring = sorted([j for j in main if j.get("hm")], key=lambda j: -j["hm"])[:10]
    if hiring:
        body += (f"<h2>Roles hiring the most {p['plural']}</h2><p>Based on how many people each platform brought on "
                 f"in the past month.</p>{B.job_table(hiring, show_hires=True)}")
    body += f"<h2>All {s['n']} open roles for {p['plural']}</h2>{B.job_table(sorted(main, key=lambda j: (j['c'], -(j.get('hi') or 0))))}"
    if also:
        body += f"<h2>{e(p['also_title'])}</h2><p>Roles outside the main list that often suit {p['plural']}.</p>{B.job_table(by_pay(also)[:30])}"
    body += ("<h2>How to get hired</h2><ol><li>Pick the best-paying role you clearly qualify for. On Mercor and Micro1 the first "
             "role you're accepted to shapes what you're offered next.</li><li>Make your resume specific: licenses, years, "
             "specialties and tools.</li><li>Prepare for a short AI video interview. Read the "
             "<a href=\"/mercor-interview/\">Mercor interview guide</a>.</li><li>Apply to several roles. One finished interview "
             "can count for other roles on the same platform.</li></ol>")
    faqs = [
        (f"How much do {p['plural']} make training AI?",
         (f"Open roles for {p['plural']} pay up to {money(s['max'])} an hour, with a typical top rate of {money(s['med'])}/hr. "
          if s["max"] else "Pay varies by project. ") + "Specialists and people with more experience are offered the higher rates."),
        (f"Do {p['plural']} need AI experience for these jobs?",
         f"No. Platforms hire {p['plural']} for their professional knowledge. {p['need']}"),
        (f"Which platforms hire {p['plural']} for AI training?",
         f"Today's open roles come from {plat_txt(s['by'])}. Compare them on the <a href=\"/mercor-jobs/\">Mercor</a>, "
         "<a href=\"/micro1-jobs/\">Micro1</a> and <a href=\"/terac-jobs/\">Terac</a> pages."),
    ]
    slug = f"ai-training-jobs-for-{p['slug']}"
    crumbs = [("Home", f"{DOMAIN}/"), ("AI training jobs by profession", f"{DOMAIN}/ai-training-jobs-by-profession/"),
              (p["h1"], f"{DOMAIN}/{slug}/")]
    intro = f"Remote AI training roles that pay {p['plural']} for what they already know, with pay rates, requirements and how to apply."
    url = B.page(slug, title, desc, p["h1"], intro, updated, body, faqs, crumbs,
                 itemlist=(f"Highest-paying AI training jobs for {p['plural']}", [j["t"] for j in top[:10]]))
    return url, (p["h1"].replace("AI Training Jobs for ", ""), s["n"], s["max"], slug)


def hub(slug, h1, title, desc, intro, rows, updated):
    cards = "".join(f'<a class="hubc" href="/{s}/"><strong>{e(n)}</strong><span>{c} open roles · up to {money(m)}/hr</span></a>'
                    for n, c, m, s in rows)
    body = (f'<p class="answer">{intro}</p><style>.hubs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:12px}}'
            '.hubc{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;text-decoration:none;color:var(--ink)}'
            '.hubc strong{display:block;font:700 19px "Red Hat Display",sans-serif}.hubc span{font-size:14px;color:var(--mute)}</style>'
            f'<div class="hubs">{cards}</div>')
    crumbs = [("Home", f"{DOMAIN}/"), (h1, f"{DOMAIN}/{slug}/")]
    return B.page(slug, title, desc, h1, desc, updated, body, None, crumbs)


# ----------------------------------------------------------- pay report ----
def pay_report(jobs, updated, hist):
    today = dt.date.fromisoformat(updated)
    week_ago = (today - dt.timedelta(days=7)).isoformat()
    s = summary(jobs)
    new_week = [j for j in jobs if j.get("fs", "") > week_ago]
    prior = [h for h in hist if h["date"] <= week_ago]
    base = prior[-1] if prior else (hist[0] if hist and hist[0]["date"] != updated else None)
    if base:
        diff = s["n"] - base["n"]
        trend = (f"That's {abs(diff)} {'more' if diff >= 0 else 'fewer'} than on {B.human_date(base['date'])} "
                 f"({base['n']} roles).")
    else:
        trend = f"Daily tracking for this report began on {B.human_date(hist[0]['date'] if hist else updated)}."
    fstats = []
    for f, n in s["fields"]:
        h = [j["hi"] for j in hourly(jobs) if j["c"] == f]
        lo = [j["lo"] for j in hourly(jobs) if j["c"] == f and j.get("lo")]
        fstats.append((f, n, statistics.median(h) if h else None, min(lo) if lo else None, max(h) if h else None))
    paid = sorted([x for x in fstats if x[2]], key=lambda x: -x[2])
    best, worst = paid[0], paid[-1]
    ww = hourly([j for j in jobs if j.get("lk") == "g"])
    us = hourly([j for j in jobs if j.get("lk") in ("us", "us+")])
    med_ww = statistics.median([j["hi"] for j in ww]) if ww else 0
    med_us = statistics.median([j["hi"] for j in us]) if us else 0
    answer = (f"<strong>As of {B.human_date(updated)}, {s['n']} AI training jobs are open on Mercor, Micro1 and Terac.</strong> "
              f"The typical top hourly rate is {money(s['med'])}/hr. {best[0]} pays the most (typical top rate {money(best[2])}/hr) "
              f"and {worst[0]} the least ({money(worst[2])}/hr). {len(new_week)} roles appeared in the past 7 days. {trend}")
    body = f'<p class="answer">{answer}</p>'
    body += statbox([(s["n"], "open roles"), (f"{money(s['med'])}/hr", "typical top rate"),
                     (len(new_week), "new in 7 days"), (f"{money(s['max'])}/hr", "highest rate listed")])
    rows = "".join(f"<tr><td>{e(f)}</td><td>{n}</td><td>{e(money(m)+'/hr') if m else '–'}</td>"
                   f"<td>{e(money(a)+'–'+money(b)+'/hr') if a and b else 'Per task or one-time'}</td></tr>"
                   for f, n, m, a, b in sorted(fstats, key=lambda x: -(x[2] or 0)))
    body += ("<h2>AI training pay by field</h2><p>Typical top rate is the median of each hourly role's maximum listed rate.</p>"
             "<div class=\"scroll\"><table class=\"stack\"><thead><tr><th>Field</th><th>Open roles</th><th>Typical top rate</th>"
             f"<th>Range</th></tr></thead><tbody>{rows}</tbody></table></div>")
    prow = ""
    for p, n in s["by"].most_common():
        js = [j for j in jobs if j["co"] == p]
        ps = summary(js)
        prow += (f"<tr><td>{e(p)}</td><td>{n}</td><td>{e(money(ps['med'])+'/hr') if ps['med'] else '–'}</td>"
                 f"<td>{e(money(ps['max'])+'/hr') if ps['max'] else '–'}</td><td>{round(100*ps['ww']/n)}%</td>"
                 f"<td>{sum(1 for j in new_week if j['co']==p)}</td></tr>")
    body += ("<h2>AI training pay by platform</h2><div class=\"scroll\"><table class=\"stack\"><thead><tr><th>Platform</th>"
             "<th>Open roles</th><th>Typical top rate</th><th>Highest rate</th><th>Open worldwide</th><th>New in 7 days</th>"
             f"</tr></thead><tbody>{prow}</tbody></table></div>")
    body += ("<h2>Does where you live change the pay?</h2>"
             f"<p>Roles limited to US-based workers have a typical top rate of {money(med_us)}/hr, compared with "
             f"{money(med_ww)}/hr for roles open worldwide. {s['ww']} of {s['n']} roles ({round(100*s['ww']/s['n'])}%) accept "
             "applicants from any country. See <a href=\"/ai-training-jobs-by-country/\">AI training jobs by country</a>.</p>")
    nw = by_pay(hourly(new_week))[:15]
    if nw:
        body += f"<h2>Highest-paying new roles this week</h2>{B.job_table(nw)}"
    hiring = sorted([j for j in jobs if j.get("hm")], key=lambda j: -j["hm"])[:10]
    if hiring:
        body += f"<h2>Roles hiring the most people</h2><p>Based on Mercor's count of people hired in the past month.</p>{B.job_table(hiring, show_hires=True)}"
    if len(hist) > 1:
        trows = "".join(f"<tr><td>{B.human_date(h['date'])}</td><td>{h['n']}</td><td>{h.get('new', 0)}</td>"
                        f"<td>{e(money(h['med'])+'/hr') if h.get('med') else '–'}</td></tr>" for h in reversed(hist[-14:]))
        body += ("<h2>Daily trend</h2><div class=\"scroll\"><table class=\"stack\"><thead><tr><th>Date</th><th>Open roles</th>"
                 f"<th>New that day</th><th>Typical top rate</th></tr></thead><tbody>{trows}</tbody></table></div>")
    body += ("<h2>Methodology</h2><p>We collect every public listing on Mercor, Micro1 and Terac once a day and record the pay "
             "each platform shows. Fields are assigned from the platform's category or the job title. Hourly figures only include "
             "roles paid by the hour, and the 'typical top rate' is the median of each role's maximum rate. A role counts as new on "
             "the day it first appears in our data. Pay is what platforms list, not what workers report earning.</p>"
             "<p><a href=\"report.csv\">Download the pay-by-field data (CSV)</a></p>"
             "<h2>Cite this report</h2><p>You're welcome to use these figures with a link back. Suggested citation: "
             f"<em>AI Training Job Board, “AI Training Jobs Pay Report,” updated {B.human_date(updated)}, "
             f"{DOMAIN}/ai-training-jobs-pay-report/</em></p>")
    faqs = [
        ("How much do AI training jobs pay in 2026?",
         f"Across {s['n']} open roles on {B.human_date(updated)}, the typical top hourly rate is {money(s['med'])}/hr and the highest "
         f"listed rate is {money(s['max'])}/hr. {best[0]} roles pay the most."),
        ("Which AI training jobs pay the most?",
         "By field, the highest typical top rates today are " + ", ".join(f"{f} ({money(m)}/hr)" for f, _, m, _, _ in paid[:3]) + "."),
        ("How many AI training jobs are open right now?",
         f"{s['n']} across Mercor ({s['by'].get('Mercor', 0)}), Micro1 ({s['by'].get('Micro1', 0)}) and Terac ({s['by'].get('Terac', 0)}), "
         f"with {len(new_week)} added in the past 7 days."),
    ]
    extra = {"@type": "Dataset", "name": "AI training jobs pay by field", "description": "Daily snapshot of listed pay for remote AI training jobs on Mercor, Micro1 and Terac, by field.",
             "url": f"{DOMAIN}/ai-training-jobs-pay-report/", "dateModified": updated, "creator": {"@id": f"{DOMAIN}/#org"},
             "license": "https://creativecommons.org/licenses/by/4.0/", "isAccessibleForFree": True,
             "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{DOMAIN}/ai-training-jobs-pay-report/report.csv"}}
    url = B.page("ai-training-jobs-pay-report", f"AI Training Jobs Pay Report ({today:%B %Y}): Pay by Field & Platform",
                 f"How much AI training jobs pay right now: typical rates by field and platform across {s['n']} open roles, new roles this week and trends. Updated daily.",
                 "AI Training Jobs Pay Report", "Original data on what AI training jobs pay, from every open listing on Mercor, Micro1 and Terac. Updated every day.",
                 updated, body, faqs, article=True, extra_graph=[extra])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "field", "open_roles", "typical_top_hourly_usd", "min_hourly_usd", "max_hourly_usd"])
    for f, n, m, a, b in fstats:
        w.writerow([updated, f, n, m if m is not None else "", a if a is not None else "", b if b is not None else ""])
    open(os.path.join(SITE, "ai-training-jobs-pay-report", "report.csv"), "w", encoding="utf-8").write(buf.getvalue())
    return url


# ---------------------------------------------------------------- build ----
def build_extra(jobs, updated, hist):
    urls, links = [], {}
    urls.append(pay_report(jobs, updated, hist))
    crows = []
    for slug, name, code, lang in COUNTRIES:
        u, (cap, n, m) = country_page(slug, name, code, lang, jobs, updated)
        urls.append(u)
        crows.append((cap, n, m, f"ai-training-jobs-{slug}"))
    prows = []
    for p in PROFESSIONS:
        u, row = profession_page(p, jobs, updated)
        urls.append(u)
        prows.append(row)
    urls.append(hub("ai-training-jobs-by-country", "AI Training Jobs by Country", "AI Training Jobs by Country: Remote Roles Open Where You Live",
                    "Find remote AI training jobs you can apply to from your country, with pay rates and roles that list your country.",
                    f"Most AI training jobs ({sum(1 for j in jobs if j.get('lk') == 'g')} of {len(jobs)} today) are open worldwide. "
                    "Pick your country to see every role you can apply to, including roles limited to a few countries and local-language work.",
                    crows, updated))
    urls.append(hub("ai-training-jobs-by-profession", "AI Training Jobs by Profession", "AI Training Jobs by Profession: Nurses, Doctors, Lawyers, Engineers & More",
                    "AI training jobs grouped by profession, with pay rates and requirements for nurses, doctors, lawyers, engineers, teachers and more.",
                    "AI companies pay professionals for what they already know. Pick your profession to see open roles, pay and what you need to apply.",
                    prows, updated))
    links["countries"], links["professions"] = crows, prows
    return urls, links
