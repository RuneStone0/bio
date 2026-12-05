# me.rtk-cv.dk

Rune Kristensen's personal site: who he is, what he has run, and what he builds.
Static, one page, no trackers, no cookies, no analytics.

- **Exposure class:** public (reachable from the internet).
- **Hosting:** Cloudflare Pages, custom domain `me.rtk-cv.dk` (DNS zone `rtk-cv.dk` is on Cloudflare).
- **Stack:** plain HTML, one CSS file, one line of JavaScript, self-hosted WOFF2 fonts.
  This deviates from the default Next.js stack in `web-app-standard` on purpose: a static one-pager
  has no data resources, no auth and no server, so a build tool would add a dependency and nothing else.

## Layout

```
public/            everything that gets served
  index.html       the page
  styles.css       all styling, tokens first, dark and light from prefers-color-scheme
  app.js           footer year only
  fonts/           Instrument Serif, Inter, JetBrains Mono (latin subsets, self-hosted)
  og.png           1200x630 share card
  img/             portrait in 480/960 webp, plus a jpg fallback
  _headers         Cloudflare Pages headers: CSP, HSTS, cache rules
  health           static JSON health file, served as application/json
  robots.txt, sitemap.xml, llms.txt, llms-full.txt
scripts/
  build.py         stamps the JSON-LD CSP hash, the sitemap lastmod and health
  check_llms.py    fails when a section or link on the page is missing from llms-full.txt
  e2e.py           runs tests/e2e/baseline.json: every route, artefact and header
  render.mjs       regenerates og.png and the icon PNGs
  serve.py         local preview that applies _headers exactly like Cloudflare does
  audit.mjs        headless checks: overflow at 320/390/1440, fonts, JSON-LD, tap targets
  review.mjs       contrast in both themes, anchor offsets, 200% zoom, console errors
tests/e2e/
  baseline.json    the manifest e2e.py executes
```

## Local preview

```bash
python3 scripts/serve.py 8098     # http://127.0.0.1:8098
node scripts/audit.mjs http://127.0.0.1:8098
node scripts/review.mjs http://127.0.0.1:8098 dark
python3 scripts/e2e.py            # serves 8097 itself, applies _headers
python3 scripts/check_llms.py
```

## Editing

1. Change `public/index.html` (and `styles.css` if needed).
2. Run `python3 scripts/build.py`. It recomputes the CSP hash for the inline JSON-LD. Skipping this
   breaks structured data under the strict CSP: the hash in `_headers` must match the script text.
3. Refresh `og.png` with `node scripts/render.mjs` if the name, role or stats change.
4. Re-run the audit, then commit.

Content facts live in `index.html`, `llms.txt` and `llms-full.txt`. The machine-readable files stay
hand-written, because the page is hand-written and a generator would be more machinery than the site,
but `scripts/check_llms.py` fails CI when a heading or outbound link on the page is missing from
`llms-full.txt`, so the mirror cannot silently fall behind.

## Deploy

Cloudflare Pages project `bio`, connected to this GitHub repo. Production branch `main`, build command
`python3 scripts/build.py` (stamps the CSP hash, sitemap lastmod and health commit from
`CF_PAGES_COMMIT_SHA`), output directory `public`. Every push to `main` builds and deploys
automatically; PRs get preview deployments.

The custom domain `me.rtk-cv.dk` is a proxied CNAME to `bio-eh2.pages.dev`, so the zone's WAF, cache and
TLS sit in front of the Pages deployment.

Manual fallback, direct upload from this machine:

```bash
npx wrangler pages deploy public --project-name=bio --branch=main
```

That path needs a `CLOUDFLARE_API_TOKEN` with **Cloudflare Pages: Edit**; the normal path needs no token.
The 1Password item on `paper` (`dash.cloudflare.com API Token`) is DNS-scoped only and cannot deploy.

Every push runs `.github/workflows/ci.yml`: the build stamps must match the committed files, `llms.txt`
must still match the page, and the e2e baseline must pass. Deployment itself is Cloudflare's job.

All asset paths are relative, so the same files would also work under a subpath; canonical, Open Graph
and sitemap URLs always point at `me.rtk-cv.dk`.

## Standards (`web-app-standard`)

Public static one-pager. Gate items that do not apply are marked N/A rather than skipped silently.

| Gate | Where it stands |
|---|---|
| Exposure class | public, stated at the top |
| `/api/v1` contract | N/A: no data resources, the page is the artefact |
| Machine-readable entry | `llms.txt` + `llms-full.txt`, curated, with `scripts/check_llms.py` failing CI when a heading or outbound link drifts |
| Health and deploy identity | `/health` JSON with status, commit and build time; commit comes from `CF_PAGES_COMMIT_SHA` |
| Responsive, 200% zoom | checked at 320/390/720/1440, no horizontal scroll, 44px tap targets, `scripts/review.mjs` covers zoom |
| Manifest, no service worker | `site.webmanifest` + 192/512 icons, deliberately no SW |
| Deep links | section anchors, with `scroll-margin-top` clearing the sticky header |
| Tables | N/A |
| Theming | system dark/light only, CSS tokens only, every text pair measured at or above 4.5:1 in both themes |
| One schema source | N/A: no request or response types |
| Auth | N/A: anonymous public content, no accounts |
| Quality gates | deviates: no npm toolchain. `tests/e2e/baseline.json` + `scripts/e2e.py` (stdlib Python) and `audit.mjs` (headless Chromium) replace Playwright and Vitest, because there is no build to unit test and a JS toolchain would be all dependency, no coverage |
| Ops | N/A: static host, no container, no database, no logs of its own |
| Public metadata | canonical, OG/Twitter, JSON-LD `Person`, sitemap with stamped `lastmod`, robots |
| Security overlay | Dependabot weekly on Actions; no runtime dependencies to audit; Semgrep not wired, accepted for ~40 lines of JS |

One edge behaviour: the zone has Cloudflare Web Analytics on, so the edge injects its beacon into the
HTML. `script-src 'self'` blocks it, which is the intended outcome for a page with no analytics; the
only trace is a CSP console message.

