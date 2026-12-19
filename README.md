# AI Training Job Board – setup guide

Your domain: **aitrainingjobboard.com** (registered at Namecheap)

This folder is your whole website plus a robot that refreshes the job listings every day.

```
site/                      ← the website (this is what visitors see)
  index.html               ← job board
  about.html, disclosure.html, privacy.html
  robots.txt, sitemap.xml  ← help Google find your pages
  jobs.json                ← all listings (rewritten daily)
scripts/refresh_jobs.py    ← fetches fresh jobs from Mercor, Micro1 and Terac
.github/workflows/refresh-jobs.yml  ← runs that script every day on GitHub
```

Total cost: your domain renewal (about $16/year after the first year). GitHub and Cloudflare are free at this size.

---

## Step 1 – Set up your email address (5 min)

The site lists **hello@aitrainingjobboard.com**. Namecheap forwards it to your normal inbox for free:

1. In Namecheap go to **Domain List → Manage** next to aitrainingjobboard.com.
2. Open the **Redirect Email** section (it may be called Email Forwarding) and add: alias `hello` → your personal email.
3. Do this **after** Step 5 if you move the domain to Cloudflare, because Cloudflare will then handle it instead: in Cloudflare, open your domain → **Email → Email Routing** and add the same forwarding there.

Optional: add one or two sentences about yourself to `site/about.html` under the first paragraph. Visitors trust a real person more than a faceless site.

## Step 2 – Put the files on GitHub (10 min)

1. Create a free account at github.com.
2. Click **New repository**. Name it anything (e.g. `ai-jobs-site`). Private is fine. Click **Create repository**.
3. On the new repository page, click **uploading an existing file**.
4. Drag in everything from this folder **including the hidden `.github` folder** (on Mac press Cmd+Shift+. in Finder to show hidden folders; on Windows turn on View → Hidden items). Click **Commit changes**.
5. Check that the repository shows `site`, `scripts` and `.github`.

## Step 3 – Turn on the daily update (2 min)

1. In your repository, open **Settings → Actions → General**.
2. Under **Workflow permissions** choose **Read and write permissions** and save.
3. Open the **Actions** tab, click **Refresh job listings**, then **Run workflow** to test it.
4. After a minute or two it should show a green tick, and `site/jobs.json` will have a new commit.

From then on it runs every morning by itself.

**If a run shows a warning:** open the run and read the log. A line like `WARNING Mercor: ...` means that platform couldn't be reached or changed its page. The site keeps that platform's previous listings, and the other platforms still update. If the same platform fails several days in a row, its page has probably changed and the script needs a small fix.

## Step 4 – Publish with Cloudflare Pages (10 min)

1. Create a free account at dash.cloudflare.com.
2. Go to **Workers & Pages → Create → Pages → Connect to Git** and pick your repository.
3. Build settings:
   - Framework preset: **None**
   - Build command: *(leave empty)*
   - Build output directory: **site**
4. Click **Save and Deploy**. You'll get a free address like `your-project.pages.dev`. Open it and check the jobs load.

Every time the daily update saves new jobs, Cloudflare republishes the site automatically.

## Step 5 – Connect aitrainingjobboard.com (15 min, then up to a day to take effect)

Cloudflare Pages needs Cloudflare to run the domain's DNS. You keep the domain registered at Namecheap; you only change where it points.

1. In Cloudflare, click **Add a domain**, enter `aitrainingjobboard.com`, and choose the **Free** plan.
2. Cloudflare shows you **two nameservers** (like `ana.ns.cloudflare.com`). Keep that tab open.
3. In Namecheap: **Domain List → Manage → Nameservers**, choose **Custom DNS**, paste the two Cloudflare nameservers, and click the green tick.
4. Wait for Cloudflare's email saying the domain is active (usually under an hour, sometimes up to a day).
5. In your Pages project: **Custom domains → Set up a custom domain** → enter `aitrainingjobboard.com`. Repeat for `www.aitrainingjobboard.com`.
6. Visit https://aitrainingjobboard.com and check the jobs load.

## Step 6 – Tell Google about the site (10 min)

1. Go to search.google.com/search-console and add a **Domain** property for `aitrainingjobboard.com`.
2. Google gives you a TXT record. Add it in Cloudflare under **DNS → Records → Add record** (type TXT), then click Verify.
3. In Search Console open **Sitemaps** and submit `sitemap.xml`.

Google usually starts showing the site within a few days to a few weeks.

## Changing referral links later

Your referral links are at the top of `scripts/refresh_jobs.py` (Mercor, Micro1 code, Terac) and in `site/index.html` (search for `const REF=`). Change both places, then run the workflow by hand from the Actions tab.

## Before you launch, double-check

- [ ] Email forwarding works (send a test to hello@aitrainingjobboard.com)
- [ ] The jobs load on your `.pages.dev` address, on a phone too
- [ ] A few Apply buttons open the right Mercor, Micro1 and Terac pages
- [ ] You've read each platform's referral terms (Mercor, Micro1 and Terac all ban misleading claims and spam)
- [ ] The Privacy and Disclosure pages are general templates, not legal advice. If you add analytics or an email newsletter, update the privacy page first.
