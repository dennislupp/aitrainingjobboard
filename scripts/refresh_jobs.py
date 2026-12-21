#!/usr/bin/env python3
"""
Rebuilds site/jobs.json from Mercor, Micro1 and Terac.

Run:  python3 scripts/refresh_jobs.py
Needs only the Python standard library (3.9+).

If one platform can't be reached or its page changes, that platform's
previous listings are kept and a warning is printed, so the site never
goes blank. The other platforms still update.
"""
import datetime as dt
import json
import math
import os
import re
import sys
import urllib.request

from referral_links import fields, mercor_id

# ---- Your referral links ---------------------------------------------------
MICRO1_CODE = "481479f5-652e-4696-b838-52d965d84bd2"
# -----------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "jobs.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
NOW = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def get(url, accept="text/html"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept,
                                               "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def is_new(iso):
    try:
        return (NOW - dt.datetime.fromisoformat(iso[:19])).days <= 7
    except ValueError:
        return False


def first_sentence(text, lo=30, hi=170):
    text = re.sub(r"\*\*[^*]+\*\*", "", text or "")
    text = re.sub(r"[#*_>\[\]]", "", text)
    text = " ".join(text.split())
    text = re.sub(r"^(About the (Role|Project|Opportunity)|Role Overview|Overview|Summary)[:\s]*",
                  "", text, flags=re.I)
    m = re.match(r"(.{%d,%d}?[.!?])(\s|$)" % (lo, hi), text)
    if m:
        return m.group(1)
    return (text[:150].rsplit(" ", 1)[0] + "…") if len(text) > 150 else text


# Keyword fallback for listings with no field label. First match wins.
KW = [
    ("Legal", r"\blaw\b|legal|litigat|attorney|lawyer|paralegal|counsel"),
    ("Military & Government", r"militar|defen[cs]e|national security|(?<!artificial )(?<!business )intelligence|veteran|munition|firearm|ordnance|"
                              r"rocket|naval|special (operations|agent)|federal|state (hr|procure|disab)|government|"
                              r"geopolit|ihl|va claims|social security|humanitarian"),
    ("Video & Data Collection", r"video record|recorder|gravador|data sourcing|taxpayer|home video"),
    ("Healthcare", r"physician|doctor|nurs|medic|clinic|surg|derma|pharm|dental|health|therap|neurolog|urolog|"
                   r"oncolog|patient|sleep|nutrition|psychiat|radiolog|cardio|respirat"),
    ("Legal", r"\blaw|legal|litigat|attorney|lawyer|paralegal|counsel"),
    ("Finance", r"financ|bank|invest|trader|trading|account|tax|audit|insurance|loan|underwrit|wealth|equity|cpa|"
                r"claims|auction|budget|grant|fp&a"),
    ("Software", r"software|developer|coding|python|javascript|typescript|rust|devops|swe\b|open source|cyber|"
                 r"programmer|llm|it operations|godot|deployment"),
    ("Data", r"data|analyst|analytics|statistic|machine learning|\bml\b"),
    ("Languages & Audio", r"language|linguist|translat|native|speaker|voice|audio|music|bilingual|transcri|"
                          r"spanish|french|german|japanese|korean|arabic|hindi|portuguese|brazil"),
    ("Engineering", r"engineer|cad\b|cam |surveyor|inspector|ndt|trades|foreman|construction|elevator|architect|"
                    r"coatings|lumber|cargo|freight|parcel|flight|fire officer|fleet|materials|revit"),
    ("Science", r"physic|chemi|biolog|scien|research|math|astro"),
    ("Creative", r"film|video|design|artist|creative|photo|writer|writing|editor|animation|media"),
    ("Business", r"business|marketing|sales|hr\b|human resources|consult|operations|customer|product|staffing|"
                 r"recruit|strategist|project lead|support|decision makers|manager|professionals"),
    ("Generalist", r"generalist|general|feedback|survey|study|user|annotator"),
]


def classify(text):
    t = text.lower()
    for cat, rx in KW:
        if re.search(rx, t):
            return cat
    return "Other"


# ---------------------------------------------------------------- Mercor ----
MERCOR_DOMAINS = {
    "Software Engineering": "Software", "Medicine": "Healthcare",
    "Life, Physical, and Social Science": "Science", "Language and Audio": "Languages & Audio",
    "Finance": "Finance", "Business Operations": "Business", "Other Engineering": "Engineering",
    "Arts & Design": "Creative", "Data Analysis": "Data", "Law": "Legal",
    "Humanities": "Other", "Miscellaneous": "Other",
}


def parse_mercor(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    data = json.loads(m.group(1))
    listings = None
    for q in data["props"]["pageProps"]["dehydratedState"]["queries"]:
        d = q.get("state", {}).get("data")
        if isinstance(d, dict) and isinstance(d.get("listings"), list):
            listings = d["listings"]
            break
    out = []
    for x in listings:
        if x.get("status") != "active" or x.get("isPrivate") or x.get("deletedAt"):
            continue
        e = x.get("eligibleLocation") or []
        if not e:
            loc, lk = "Global", "g"
        elif e == ["USA"]:
            loc, lk = "US only", "us"
        elif "USA" in e and len(e) <= 6:
            loc, lk = ", ".join(e), "us+"
        elif len(e) <= 4:
            loc, lk = ", ".join(e), "o"
        else:
            loc, lk = f"{len(e)} countries", "o"
        if "Bay Area" in (x.get("location") or ""):
            loc = f"Bay Area, CA ({x.get('workArrangement')})"
        title = " ".join(x["title"].split())
        cat = MERCOR_DOMAINS.get(x.get("listingDomain")) or classify(title)
        out.append({
            "t": title, "c": cat, "lo": x.get("rateMin") or 0, "hi": x.get("rateMax") or x.get("rateMin") or 0,
            "f": x.get("payRateFrequency") or "hourly", "h": x.get("hoursPerWeek"),
            "l": loc, "lk": lk, "p": (x.get("postedAt") or "")[:10], "n": is_new(x.get("postedAt") or ""),
            "d": first_sentence(x.get("description")), "co": "Mercor",
            **fields("Mercor", mercor_id(x)),
            "hm": x.get("recentCandidatesCount") or 0, "sl": x.get("remainingSlots") or 0,
            **({"e": e} if e else {}),  # eligible country codes (ISO3), used by the country pages
        })
    return out


def fetch_mercor():
    return parse_mercor(get("https://work.mercor.com/explore"))


# ---------------------------------------------------------------- Micro1 ----
MICRO1_DOMAINS = {
    "medicine": "Healthcare", "law": "Legal", "software-engineering": "Software",
    "applied-engineering": "Engineering", "robotics": "Video & Data Collection",
    "sciences-research": "Science", "language-audio": "Languages & Audio", "sales-marketing": "Business",
    "generalist": "Generalist", "ai-machine-learning": "Software", "business-operations": "Business",
    "cybersecurity": "Software", "arts-design": "Creative", "education": "Other", "finance": "Finance",
    "retail-hospitality": "Business", "skilled-trades-construction": "Engineering",
    "data-analysis": "Data", "humanities": "Other",
}


def micro1_location(title):
    if re.search(r"\bUS\b|U\.S\.|United States|US-based|Federal|\bState\b|VA Claims|Social Security|Taxpayer", title):
        return "US-based", "us"
    if "LATAM" in title:
        return "Latin America", "o"
    if "Germany" in title:
        return "Germany", "o"
    if "Gravador" in title:
        return "Brazil (Portuguese)", "o"
    return "Remote", "g"


def parse_micro1(items):
    out = []
    for x in items:
        title = " ".join(x["job_name"].split())
        hr = x.get("ideal_hourly_rate")
        mo = (x.get("ideal_monthly_salary_min"), x.get("ideal_monthly_salary_max"))
        yr = x.get("ideal_yearly_compensation")
        if hr:
            lo, hi, f = hr.get("min") or 0, hr.get("max") or hr.get("min") or 0, "hourly"
        elif mo[0]:
            lo, hi, f = mo[0], mo[1] or mo[0], "monthly"
        elif yr:
            lo, hi, f = yr.get("min") or 0, yr.get("max") or 0, "yearly"
        else:
            lo, hi, f = 0, 0, "varies"
        full_time = x.get("engagement_type") == "full-time"
        if f == "hourly" and hi > 1000:      # a salary filed as an hourly rate
            f, full_time = "yearly", True
        # Staff roles sometimes carry a salary code in the hourly field (e.g. 7-8); show "See listing"
        if f == "hourly" and hi <= 10 and not re.search(r"video|record|gravador|data entry|annotat|latam", title, re.I):
            lo, hi, f = 0, 0, "varies"
        loc, lk = micro1_location(title)
        if x.get("location_type") == "hybrid":
            loc = "Hybrid"
        skills = ", ".join(s.strip() for s in (x.get("skills") or [])[:4])
        cat = MICRO1_DOMAINS.get(x.get("domain_slug")) or classify(title)
        posted = x.get("date_posted") or ""
        out.append({
            "t": title, "c": cat, "lo": lo, "hi": hi, "f": f, "h": None, "l": loc, "lk": lk,
            "p": posted[:10], "n": is_new(posted.replace(" ", "T")),
            "d": ("Skills: " + skills) if skills else "", "co": "Micro1", "hm": 0,
            "sl": x.get("no_of_openings") or 0, "hd": x.get("is_high_demand_job") == "1",
            "u": x.get("apply_url") or "", "ft": full_time,
        })
    return out


def fetch_micro1():
    base = f"https://prod-api.micro1.ai/api/v1/job/portal/referral/{MICRO1_CODE}/jobs"
    items, page, total = [], 1, None
    while total is None or len(items) < total:
        r = json.loads(get(f"{base}?page={page}&limit=100", accept="application/json"))
        total = r.get("total") or 0
        batch = r.get("data") or []
        if not batch:
            break
        items += batch
        page += 1
        if page > 30:
            break
    return parse_micro1(items)


# ----------------------------------------------------------------- Terac ----
TERAC_UNITS = {"/hr": "hourly", "one-time": "one-time", "/task": "per-task"}


def parse_terac(html):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, re.S)
    rsc = "".join(json.loads('"' + c + '"') for c in chunks)
    i = rsc.find('{"items":[')
    items, _ = json.JSONDecoder().raw_decode(rsc[i:])
    items = items["items"]
    # Pay amounts are only in the rendered cards; the unit shown there is the reliable one.
    pay = {}
    for m in re.finditer(r'href="(?:https://terac\.com)?/opportunities/([A-Za-z0-9_-]+)(?:\?[^"]*)?".*?'
                         r'<strong[^>]*>\$([\d,.]+)</strong><span[^>]*>\s*([^<]*)</span>', html, re.S):
        if m.group(1) not in pay:
            pay[m.group(1)] = (float(m.group(2).replace(",", "")), m.group(3).strip())
    freq_default = {"HOURLY": "hourly", "ONE_TIME": "one-time", "PER_TASK": "per-task"}
    out = []
    for x in items:
        if x.get("listingStatus") != "PUBLISHED" or x["token"] not in pay:
            continue
        amount, unit = pay[x["token"]]
        f = TERAC_UNITS.get(unit) or freq_default.get(x.get("payRateFrequency"), "one-time")
        title = " ".join(x["title"].split())
        if x.get("location") == "United States" or re.search(r"\bUS\b|U\.S\.|American|United States|New York", title):
            loc, lk = "US-based", "us"
        elif "Brazil" in title:
            loc, lk = "Brazil", "o"
        else:
            loc, lk = "Remote", "g"
        posted = (x.get("publishedAt") or "").lstrip("$D")
        out.append({
            "t": title, "c": terac_cat(title, x.get("tags") or []),
            "lo": amount, "hi": amount, "f": f, "h": None, "l": loc, "lk": lk,
            "p": posted[:10], "n": is_new(posted), "d": first_sentence(x.get("shortDescription"), 30, 200),
            "co": "Terac", "hm": 0, "sl": x.get("spotsRemaining") or 0, "hd": False, **fields("Terac", x["token"]), "ft": False,
        })
    return out


def terac_cat(title, tags):
    c = classify(title)
    return c if c != "Other" else classify(title + " " + " ".join(tags))


def fetch_terac():
    return parse_terac(get("https://terac.com/opportunities"))


# ------------------------------------------------------------------ main ----
def load_previous():
    try:
        with open(OUT, encoding="utf-8") as fh:
            d = json.load(fh)
        return d["jobs"] if isinstance(d, dict) else d
    except (OSError, ValueError, KeyError):
        return []


def main():
    previous = load_previous()
    sources = [("Mercor", fetch_mercor), ("Micro1", fetch_micro1), ("Terac", fetch_terac)]
    jobs, problems = [], []
    for name, fn in sources:
        old = [j for j in previous if j.get("co") == name]
        try:
            fresh = fn()
            # A sudden collapse usually means the page changed, not that every job closed.
            if not fresh or (old and len(fresh) < len(old) * 0.3):
                raise RuntimeError(f"only {len(fresh)} listings found (had {len(old)})")
            if name in ("Mercor", "Terac"):
                direct = sum(bool(j.get("rid")) for j in fresh)
                print(f"{name}: {direct}/{len(fresh)} direct referral links")
                if not direct and any(j.get("rid") for j in old):
                    raise RuntimeError("all listing identifiers disappeared")
                # Carry existing dates across the first refresh with stable identifiers.
                legacy = {(j["t"], j["l"], j.get("p")): j["fs"] for j in old
                          if not j.get("rid") and j.get("fs")}
                for j in fresh:
                    date = legacy.get((j["t"], j["l"], j.get("p")))
                    if date and j.get("rid"):
                        j["fs"] = date
            jobs += fresh
            print(f"{name}: {len(fresh)} listings")
        except Exception as e:  # keep the old listings for this platform
            jobs += old
            problems.append(name)
            print(f"WARNING {name}: {e}. Kept {len(old)} previous listings.", file=sys.stderr)
    data = {"updated": NOW.strftime("%Y-%m-%d"), "jobs": jobs}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"Saved {len(jobs)} listings to site/jobs.json")
    # Exit code 2 = some platform kept old data (the workflow still saves the rest).
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
