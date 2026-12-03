# UI redesign: what changed and what you must configure

## Before → after (UI problems fixed)
| # | Before | After |
|---|---|---|
| 1 | Email/password, Create Account and Forgot Password forms, with email-verification gates that blocked Google users | Google-only sign-in. `email_verified` comes from the token, and the test-alert verification check is removed |
| 2 | Raw Firebase error text ("auth/popup-closed-by-user") | Plain-language errors for blocked pop-ups, cancel, network, unauthorised domain and server failures, plus a loading state |
| 3 | No onboarding: users landed on an empty dashboard | 3-step dialog (district search, level and language, test email), skippable, with a persistent nudge |
| 4 | Missing data shown as "Low" (green) | "No data" hatched badge and "Data unavailable" text, never a made-up number |
| 5 | Leaflet + OSM tiles (heavy, third-party requests) | Hand-written SVG choropleth: keyboard-focusable districts, tooltip, tap-twice on mobile, table fallback |
| 6 | Static HTML with identical titles and no canonical/hreflang/OG | Server-rendered pages with unique meta, canonical from `SITE_URL`, hreflang, OG image, JSON-LD, sitemap with alternates |
| 7 | 404/500 served as files (wrong status on some paths) | Real 404/500 status codes and an offline page |
| 8 | Language switch reloaded the page and missed strings | In-place swap of every string, persisted by cookie, crawlable `?lang=kn` URLs |
| 9 | No dark mode | Remembered dark mode toggle with AA-checked risk colours |
| 10 | Colour-only risk indicators | Colour + icon + word everywhere |
| 11 | No mobile navigation | Bottom nav + menu button. 44 px touch targets |
| 12 | Settings could not remove districts or delete the account | Primary + 4 extra districts, remove, minimum level, language, email on/off, sign out, delete account with confirm |
| 13 | Model shown as if validated | Metrics come live from `validation.json`, and the "trained on simulated data" warning appears on the home page and methodology |
| 14 | Web fonts from Google CDN, layout shift | Self-hosted woff2, preloaded, `swap` |

## Manual checklist (things only you can do)
1. **Google Search Console**: add the property for `https://flood-karnataka.vercel.app`, choose *HTML tag*, and copy the `content` value.
   - Put it in Vercel → Settings → Environment Variables as `GOOGLE_SITE_VERIFICATION` (Production), then redeploy.
   - Put the same value in GitHub → Settings → Secrets → Actions as `GOOGLE_SITE_VERIFICATION`. The `production-config` CI job fails until it is set.
   - Then submit `https://flood-karnataka.vercel.app/sitemap.xml` in Search Console.
2. **SITE_URL** in Vercel must be exactly `https://flood-karnataka.vercel.app` (no trailing slash). Canonicals, the sitemap and OG URLs are built from it.
3. **Firebase** → Authentication → Sign-in method: you may disable *Email/Password* (the UI no longer offers it). Keep *Google* enabled and `flood-karnataka.vercel.app` in Authorized domains.
4. **GitHub**: add the `CRON_SECRET` repo secret (value in `github-cron-secret.txt`) and push the repo so the 15-minute alert workflow runs.
5. **Gmail**: rotate the app password you pasted in chat earlier, then update `SMTP_PASSWORD` in Vercel.
6. **Contact page**: add your project repository or contact email to `pages.contact` in both i18n files if you want a link there.
7. **Lighthouse**: run Chrome DevTools → Lighthouse on `/` and `/district/kodagu` (mobile). This was not measured from here.
8. **District boundaries**: `geo/karnataka_districts.geojson` holds rough rectangles. For a realistic map, replace it with simplified real boundaries (same `slug` property). The SVG renderer handles Polygon and MultiPolygon as they are.
