# FloodWatch Karnataka: design system

**Principles:** calm, trustworthy, and readable on a cheap phone in heavy rain. Colour never carries meaning alone: every risk badge pairs colour with an icon and a word. A missing number shows as "Data unavailable", never as "Low".

## Tokens (`frontend/css/tokens.css`)
| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` / `--surface` | #F7F5F0 / #FFFFFF | #121614 / #1A201D | page / cards |
| `--primary` | #1F4D3A | #2F7A5A | buttons, brand |
| `--accent` / `--focus` | #2A7F7A | #4FB3AC / #6FD0C8 | links, focus ring |
| `--risk-low/medium/high` | #2E7D32 / #C77700 / #B3261E | lighter variants | map fills |
| `--risk-*-bg` + `--risk-*-text` | tint + dark text | dark tint + light text | badges (AA contrast) |
| `--risk-none` | #8A8F98 + diagonal hatch | same | no data |

- No gradients anywhere, and no purple or blue theme.
- Type: Source Serif 4 (headings), Inter (body), Noto Sans Kannada (Kannada glyphs via `unicode-range`). Fonts are self-hosted woff2 with `font-display: swap`.
- Scale: 12/14/16/20/24/32/48 px. Spacing is an 8 px grid (`--s1`…`--s10`). Radius is 12 px (8 px small).
- Icons: an inline Lucide-style sprite (`templates/_icons.html`) using `<use href="#i-…">`. No icon font, no extra request.
- Dark mode: `data-theme="dark"` on `<html>`, set before first paint from `localStorage.fw_theme` or the OS preference.

## Components (`frontend/css/app.css`)
Buttons (primary/ghost/danger/Google), card (`.card-lift` hover), risk badge, health dot (Live/Delayed/Unavailable), stat strip, SVG map with tooltip and table fallback, ranking row with sparkline, step timeline, history timeline, tabs (arrow keys), accordion (`<details>`), call buttons (`tel:`), metric tiles, gauge, bar/line charts with data tables, skeletons, empty/error states, toasts (`aria-live`), dialogs (`<dialog>`), combobox (ARIA 1.2), radio cards, onboarding progress, bottom nav (mobile).

## Motion
CSS and SVG only. The hero waves, rain and clouds use CSS keyframes, and the water level is a CSS variable fed by the statewide mean risk. Reveal-on-scroll uses IntersectionObserver with an 80 ms stagger. Count-ups and sparkline draws are short.
- `prefers-reduced-motion` turns all of it off (rain and pulses are hidden).
- Animations pause while the tab is hidden (`.paused`).
- Animation JS lives in `core.js` + `home.js`, about 4 KB gzipped.

## Pages and rendering
Jinja2 server rendering (`backend/routers/pages.py`) gives every page real HTML, a unique title and description, a canonical URL built from `SITE_URL`, hreflang en-IN/kn-IN, og/twitter tags and JSON-LD (Organization, WebSite, FAQPage, BreadcrumbList, Place). Private pages (`/login`, `/dashboard`, `/settings`, `/alerts`) are `noindex`. 404 and 500 return real status codes.

## i18n
`frontend/i18n/{en,kn}.json` have the same nested shape, and `tests/test_auth_and_i18n.py` enforces it. The server renders the chosen language (`?lang=kn` or the `fw_lang` cookie). The header toggle swaps every `[data-i18n]` node in place without reloading, then updates the cookie, `<html lang>`, title and URL.
