"""Public referral identifiers only. Never accept an arbitrary destination from a feed."""
import re

# Public referralCode from the redirect of https://t.mercor.com/U296Y.
MERCOR_CODE = "4beb4da0-23ce-9902-36d8-9d9038fed622"
TERAC_CODE = "4d7b6195"
# Verified /refer/ redirects can supply an opportunity-specific code.
TERAC_JOB_CODES = {"qlduP6QFzFhLPZCt": "712aca66"}
FALLBACK = {"Mercor": "https://t.mercor.com/U296Y", "Terac": "https://terac.com/refer/" + TERAC_CODE}


def mercor_id(record):
    # Use the public list_ identifier. Never pair cards by title or feed position.
    for key in ("listingId", "id", "listingID", "listingUuid", "listingToken", "token", "uuid", "listingKey"):
        value = record.get(key)
        if isinstance(value, str) and re.fullmatch(r"list_[A-Za-z0-9_-]+", value):
            return value
    return None


def destination(company, rid):
    if isinstance(rid, str):
        if company == "Mercor" and re.fullmatch(r"list_[A-Za-z0-9_-]+", rid):
            return (f"https://work.mercor.com/jobs/{rid}?referralCode={MERCOR_CODE}"
                    f"&utm_campaign=job&utm_content={rid}&utm_medium=direct&utm_source=referral")
        if company == "Terac" and re.fullmatch(r"[A-Za-z0-9_-]+", rid):
            # Terac passes ref into /apply/start/. Prefer a verified per-job override.
            code = TERAC_JOB_CODES.get(rid, TERAC_CODE)
            return f"https://terac.com/opportunities/{rid}?ref={code}"
    return FALLBACK[company]


def fields(company, rid):
    url = destination(company, rid)
    return {"u": url, **({"rid": rid} if url != FALLBACK[company] else {})}
