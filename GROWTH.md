# AI Training Job Board release guide

## Preview before publishing

From a checkout of this branch, run the following checks with Python 3.12 and Node 24.

```sh
python3 scripts/build_pages.py
python3 tests/check_pages.py
node tests/growth-ui.mjs
node tests/alerts.mjs
git status --short
```

The existing daily refresh builds these pages going forward. No API key belongs in git.

Test on a preview deployment with separate test bindings. Verify narrow phone widths, clipboard fallback, links, match form and the updated privacy notice. The static board works without any bindings. Referral checks verify destination patterns only. Compare referral attribution to partner dashboards using eligible traffic. Avoid self referrals.

## Counts and dashboard

Use the repository root for Cloudflare Pages Functions and site for output. Create a D1 database, apply growth.sql and bind it as DB. Set STATS_KEY as an independent long random secret in Pages. Redeploy and open /metrics.html to enter the key. Counts are anonymous aggregate Apply and Join clicks, not distinct people or hires. The public click endpoint can receive fabricated events. Use traffic controls and compare trends with platform results. Use ?utm_source=linkedin or another supported channel on campaign links. Attribution is local to the landing page. Cross-page navigation may appear as other.

## Optional mail rollout

1. Verify a sender in Resend. Check account costs and rate limits. In Pages configure FROM, MAIL_ADDRESS (business mailing address), RESEND_KEY and BOARD_SECRET. Use a separate high entropy secret for BOARD_SECRET. Keep preview and production data separate.
2. Configure rate limiting on POST /api/board for the signup action, with extra bot protection if abuse appears. The app also limits repeat confirmation requests per address to one every five minutes. Protect confirmation URLs in logs. Review privacy and sender information before collecting emails.
3. Set BOARD_SECRET in GitHub Actions secrets to match production. Set the GitHub Actions variable BOARD_ALERTS to on and the Pages variable ALERTS to on only when ready. Deploy. The scheduled workflow runs at 13:28 UTC. The email links use the production domain, so use an isolated test domain by changing root for staging. Do not use real subscriber lists for tests.
4. Test with an address you control. Confirmation expires in 24 hours. Confirmation replaces existing preferences. Only jobs first seen after confirmation are included. Weekly subscribers receive up to ten matches after seven days. Unknown hours can be included except for full-time requests. Experience matching uses job title keywords and is approximate. A minimum pay filter requires an hourly lower bound. Test unsubscribing. Monitor workflow errors and Resend bounces. There is no automatic bounce processing. A persistent provider failure can stall a batch. Limit is 500 due subscriptions per run. Scale the worker and mail plan before exceeding that limit.
5. Set ALERTS to off to stop signups and delivery. Leave the database and unsubscribe endpoint connected. Remove stale pending requests manually if scheduled cleanup is disabled.

## Marketing

The daily job refresh writes social drafts into the GitHub Actions run summary. Review listings before posting. No social account is connected by this update. Existing Telegram behavior is unchanged. Check both new pages in Search Console after publishing.
