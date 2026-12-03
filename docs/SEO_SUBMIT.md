# Google Search Console Verification & Sitemap Submission

> Note: Domain verification and Search Console submission require your Google account and DNS access, so they cannot be automated by the agent.

1. Open [Google Search Console](https://search.google.com/search-console).
2. Add your production domain (`SITE_URL`, e.g. `https://floodwatch-karnataka.org`).
3. Choose **HTML tag** verification, copy the `content="..."` token, and replace `REPLACE_ME` in `frontend/index.html`:
   `<meta name="google-site-verification" content="YOUR_TOKEN_HERE">`
4. Deploy the updated `index.html`, then click **Verify** in Search Console.
5. In Search Console, go to **Sitemaps** and submit:
   `https://your-domain/sitemap.xml`
6. Confirm `/robots.txt` is reachable and does not block public district pages (`/district/*`).
