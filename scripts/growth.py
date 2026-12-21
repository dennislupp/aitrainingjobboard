"""Validate destinations and build evergreen pages from live inventory."""
import os
from referral_links import destination
from urllib.parse import urlsplit, parse_qs, quote


def features(jobs, updated, page, table, link, refs):
    for job in jobs:
        url = link(job)
        dest = urlsplit(url)
        co = job["co"]
        if co == "Micro1":
            expected = parse_qs(urlsplit(refs[co]).query)["referralCode"]
            if (dest.netloc != "jobs.micro1.ai" or not dest.path.startswith("/post/")
                    or parse_qs(dest.query).get("referralCode") != expected):
                raise ValueError("Check micro1 referral for " + job["t"])
        elif url != destination(co, job.get("rid")) or (job.get("rid") and url == refs[co]):
            raise ValueError("Unexpected referral for " + co)
        if dest.scheme != "https":
            raise ValueError("Insecure destination")
    comparison = ['<p>Start with eligibility. Check the country, credentials and expected weekly hours before comparing advertised pay. Rates and available work can change.</p>']
    for co in ("Mercor", "Micro1"):
        rows = [j for j in jobs if j["co"] == co]
        note = ("Open a listing to review the requirements. If you see Join, copy the title and search after signup. "
                '<a href="/mercor-interview/">Prepare for the interview</a>.'
                if co == "Mercor" else "Open the exact listing and check its required skills before applying.")
        comparison.append(f"<h2>{co} · {len(rows)} listings</h2><p>{note}</p>" +
                          table(sorted(rows, key=lambda j: j.get("fs", ""), reverse=True)[:5]))
    short = [j for j in jobs if 0 < (j.get("h") or 0) < 10 and not j.get("ft")]
    pages = []
    for slug, title, intro, body in [
        ("mercor-vs-micro1", "Mercor vs micro1 for AI training jobs",
         "Compare how to apply and see five recent listings from each platform.", "".join(comparison)),
        ("ai-training-jobs-under-10-hours", "AI training jobs under 10 hours a week",
         f"{len(short)} roles list an estimate below ten hours a week. We exclude listings with unknown hours.",
         "<p>Confirm whether the estimate is a minimum or a typical workload. Ask about training time and scheduled meetings before committing.</p>" +
         (table(short) if short else "<p>No matches in this update.</p>"))]:
        pages.append(page(slug, title, intro, title, intro, updated,
                          body + '<p><a href="/ai-training-jobs-pay-report/">Compare pay by field</a> · <a href="/#jobs">All jobs</a></p>'))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as out:
            fresh = [j for j in jobs if j.get("fs") == updated]
            if not fresh:
                print(f"**Social draft** · {updated} · Compare {len(jobs)} AI training listings by field, location and advertised pay. We may earn referral rewards. https://aitrainingjobboard.com/?utm_source=social#jobs", file=out)
            for field in sorted({j["c"] for j in fresh}):
                count = sum(j.get("fs") == updated and j["c"] == field for j in jobs)
                print(f"**Social draft** · {updated} · {count} new {field} listings on AI Training Job Board. Check location and qualifications before applying. We may earn referral rewards. https://aitrainingjobboard.com/?c={quote(field, safe='')}&new=1&utm_source=social#jobs\n", file=out)
    return pages
