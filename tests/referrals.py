"""Run with python3 tests/referrals.py. Offline, no signups or referral requests."""
import json
from html import escape
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_pages as board
import build_extra
import refresh_jobs as refresh
import growth
import referral_links as links

mid = "list_AAABomG0wPw9x9j9nz5JIbZl"
token = "EgBMf-ldK1B1tUWi"
listing = dict(title="Litigation Experts", status="active", id=mid)
data = {"listings": [listing, dict(listing, id=None), dict(listing, isPrivate=True)]}
state = {"queries": [{"state": {"data": data}}]}
payload = json.dumps({"props": {"pageProps": {"dehydratedState": state}}})
mercor, fallback = refresh.parse_mercor(f'<script id="__NEXT_DATA__">{payload}</script>')
assert board.link(mercor) == f"https://work.mercor.com/jobs/{mid}?referralCode={links.MERCOR_CODE}&utm_campaign=job&utm_content={mid}&utm_medium=direct&utm_source=referral"
assert board.link(fallback) == board.REF["Mercor"]
assert links.mercor_id({"id": 3, "listingId": mid}) == mid
for bad in ("../other", "list_abc?ref=other", "list_abc#x", "", 42, None):
    for company in links.FALLBACK:
        assert links.destination(company, bad) == board.REF[company]

item = dict(listingStatus="PUBLISHED", token=token, title="Network Engineers")
chunk = json.dumps(json.dumps({"items": [item]}, separators=(",", ":")))
card = f'<a href="https://terac.com/opportunities/{token}"><strong>$10</strong><span>/hr</span></a>'
terac, = refresh.parse_terac(f'self.__next_f.push([1,{chunk}])' + card)
assert board.link(terac) == f"https://terac.com/opportunities/{token}?ref=4d7b6195"
assert links.destination("Terac", "qlduP6QFzFhLPZCt") == "https://terac.com/opportunities/qlduP6QFzFhLPZCt?ref=712aca66"
assert links.destination("Mercor", "list_AAABoonma-T2t-IdxLNIR50-").endswith(
    "&utm_content=list_AAABoonma-T2t-IdxLNIR50-&utm_medium=direct&utm_source=referral")
assert build_extra.job_key(terac) != build_extra.job_key(dict(terac, rid="other"))
assert build_extra.job_key(mercor) == build_extra.job_key(dict(mercor, u="changed"))
for job in (mercor, terac, fallback):
    html = board.job_table([job])
    assert escape(board.link(job)) in html
    assert ("copy-role" in html) == (job is fallback)
    assert (">Join " in html) == (job is fallback)
for job in (mercor, terac):
    for bad in (job["u"]+"x", job["u"].replace(job["rid"], "other"), "https://example.com/"):
        try:
            growth.features([dict(job, u=bad)], "", None, None, board.link, board.REF)
        except ValueError:
            continue
        raise AssertionError(bad)

with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "jobs.json"
    old = [dict(j, u=board.REF[j["co"]], fs="2026-12-01") for j in (mercor, terac)]
    for j in old:
        j.pop("rid")
    file.write_text(json.dumps({"jobs":old}))
    with patch.object(refresh,"OUT",str(file)), patch.object(refresh,"fetch_mercor",return_value=[mercor]), \
         patch.object(refresh,"fetch_terac",return_value=[terac]), patch.object(refresh,"fetch_micro1",return_value=[{"co":"Micro1"}]):
        assert refresh.main() == 0
        rows = json.loads(file.read_text())["jobs"]
        assert rows[0]["fs"] == rows[-1]["fs"] == "2026-12-01"
print("Direct links, fallbacks, validation and date migration passed")
