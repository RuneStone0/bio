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
public/            everything that gets served, no build step
  index.html       the page
  styles.css       all styling, tokens first, dark and light from prefers-color-scheme
  app.js           footer year only
  fonts/           Instrument Serif, Inter, JetBrains Mono (latin subsets, self-hosted)
  og.png           1200x630 share card
  _headers         Cloudflare Pages headers: CSP, HSTS, cache rules
  health           static JSON health file, served as application/json
  robots.txt, sitemap.xml, llms.txt, llms-full.txt
scripts/
  build.py         stamps the JSON-LD CSP hash into _headers and refreshes health
  render.mjs       regenerates og.png and the icon PNGs
  serve.py         local preview that applies _headers exactly like Cloudflare does
  audit.mjs        headless checks: overflow at 320/390/1440, fonts, JSON-LD, tap targets
```

## Local preview

```bash
python3 scripts/serve.py 8098     # http://127.0.0.1:8098
node scripts/audit.mjs http://127.0.0.1:8098
```

## Editing

1. Change `public/index.html` (and `styles.css` if needed).
2. Run `python3 scripts/build.py`. It recomputes the CSP hash for the inline JSON-LD. Skipping this
   breaks structured data under the strict CSP: the hash in `_headers` must match the script text.
3. Refresh `og.png` with `node scripts/render.mjs` if the name, role or stats change.
4. Re-run the audit, then commit.

Content facts live in `index.html`, `llms.txt` and `llms-full.txt`. If you change a claim in one, change
it in the other two; the machine-readable files are hand-written rather than generated, because the page
is hand-written too and a generator would be more machinery than the site.

## Deploy

Cloudflare Pages project `bio`, connected to this GitHub repo. Production branch `main`, build command
`exit 0` (there is nothing to build), output directory `public`. Every push to `main` builds and deploys
automatically; PRs get preview deployments.

The custom domain `me.rtk-cv.dk` is a proxied CNAME to `bio-eh2.pages.dev`, so the zone's WAF, cache and
TLS sit in front of the Pages deployment.

Manual fallback, direct upload from this machine:

```bash
npx wrangler pages deploy public --project-name=bio --branch=main
```

That path needs a `CLOUDFLARE_API_TOKEN` with **Cloudflare Pages: Edit**; the normal path needs no token.
The 1Password item on `paper` (`dash.cloudflare.com API Token`) is DNS-scoped only and cannot deploy.

GitHub Pages also serves a preview from `main` via `.github/workflows/pages.yml`
(`https://runestone0.github.io/bio/`). All asset paths are relative so the same files work at a domain
root and under a subpath. Canonical, Open Graph and sitemap URLs always point at `me.rtk-cv.dk`.
