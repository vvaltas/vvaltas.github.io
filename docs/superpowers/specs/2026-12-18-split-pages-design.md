# valtas.dev: split the home page into three pages

**Date:** 2026-12-18 · **Size:** small change · **Status:** approved in conversation

## Intent

After the CV content went in, the home page runs about five screens on a laptop and ten on a phone. Split it so that each part has its own page, title and share preview, and so that later write-ups and tools get pages of their own instead of lengthening the home page.

## Approaches

1. **Three pages** (picked):
   - home: hero, projects, where-I'm-headed, contact;
   - `/cv/`: education, experience, skills, honors, service;
   - `/results/support-not-curvature/`: the class-project write-up and chart.
2. Keep one page and add a table of contents. This doesn't fix titles, previews or growth.
3. One page per CV section. That's too many thin pages for five short lists.

## Design

- **Nav on every page:** `projects · cv · contact`. On the home page the links are `#projects`, `/cv/` and `#contact`. On other pages they are `/#projects`, `/cv/` and `/#contact`.
- **Home:**
  - drop the results section and the CV sections;
  - the "Support, not curvature" card links to `/results/support-not-curvature/`;
  - the about paragraph links to `/cv/`.
- **New pages:**
  - Each opens like the tool pages: an `h1` prompt that types out with the page's one cursor (`cat cv.txt`, `cat support-not-curvature.md`), then a short lede.
  - Each has its own `<title>`, description, canonical URL and og tags; all share `og.png`.
  - Each ends with the same `$ mail` footer.
  - The opening section's spacing is a `.page-head` class in `site.css`, not an inline style.
- **CV page:** the existing sections unchanged, as `h2` prompts.
- **Results page:**
  - the existing write-up, findings, chart and table;
  - a `cd ~/projects` link back to the home page's projects.
- **Sitemap** lists all three URLs. The 404 page and the tool template get the new nav.
- **Unchanged:** the thesis guard on the home card, the privacy and secret checks, the local hook, the no-JS and reduced-motion behavior, and one cursor per page.

## Left to the builder

- Page titles and descriptions, in the existing "· Vasili Valtas" style.
- Probe coverage for the new pages (nav fit and no sideways scroll at phone widths).
