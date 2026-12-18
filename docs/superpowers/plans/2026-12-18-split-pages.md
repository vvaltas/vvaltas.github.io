# Split the home page into three pages: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the CV sections to `/cv/` and the class-project write-up to `/results/support-not-curvature/`, leaving a short home page.

**Architecture:** Static HTML pages that share `site.css` and `site.js`. The new pages copy the head and nav of the existing secondary pages (404, tool template). There is no build step.

**Tech Stack:** HTML, CSS, Python stdlib checks (`tests/check_site.py`), headless-Firefox probes (`tests/probes.py`).

**Spec:** `docs/superpowers/specs/2026-12-18-split-pages-design.md`

## Global Constraints

- Exactly one `.cursor` per published page.
- Terminal decoration stays `aria-hidden`, with a `.sr-only` plain name.
- Every page is complete without JS.
- No private details, secrets or thesis results (the existing checks and the local hook enforce this).
- Same nav links on every page. Hrefs compared with any leading `/` dropped: `#projects`, `cv/`, `#contact`.

## Review Focus

1. Anchors on the home page into removed sections (`#results`, `#cv`): no link may point at an id that no longer exists. Covered by `test_internal_anchors_resolve`.
2. Nav fit on the new pages at 360–414px. Covered by the `nav-fit-cv-*` and `nav-fit-results-*` probes.
3. Old shared links to `valtas.dev/#cv` or `/#results`: they land at the top of the home page, which is acceptable. The nav's `cv` points to `/cv/`.
4. Typing on the new pages must finish and show the full prompt. Covered by the `hash-arrival`-style probe `typed-cv`.

---

### Task 1: Three pages

**Files:**
- Create: `cv/index.html`, `results/support-not-curvature/index.html`
- Modify: `index.html`, `404.html`, `tools/_template/index.html`, `assets/css/site.css`, `sitemap.xml`, `docs/style-guide.md`, `tests/check_site.py`, `tests/probes.py`

- [ ] **Step 1: Write the tests first:**
  - `test_home_content`:
    - home ids are `projects`, `about` and `contact`; `results` and `education` are absent;
    - the home page links to `/cv/` and `/results/support-not-curvature/`.
  - New `test_cv_page`:
    - ids `education`, `experience`, `skills`, `honors`, `service` and `contact`;
    - needles `Computational Chemistry concentration` and `STEM Nova`;
    - canonical `https://valtas.dev/cv/`.
  - New `test_results_page`:
    - canonical `https://valtas.dev/results/support-not-curvature/`;
    - needle `Any carbon support helps`;
    - an sr-only `<table>` with 5 data rows.
  - New `test_page_meta`: each sitemap page has a `<title>`, a description, a canonical URL equal to its sitemap URL, `og:title` and `og:url`.
  - New `test_internal_anchors_resolve`: every `href="#x"` on a page has `id="x"` on that page, and every `href="/#x"` has `id="x"` in `index.html`.
  - `test_nav_same_everywhere`: add the two new pages.
  - `test_sitemap`: the three URLs.
  - Probes:
    - `nav-fit` for `/cv/` and the results page at 360, 375, 390 and 414;
    - `no-hscroll` for both pages at 360;
    - `typed-cv` (FAST): the `.cmd` reads `cat cv.txt`.
- [ ] **Step 2: Run** both suites. Expected: the new checks FAIL (missing files and ids).
- [ ] **Step 3: Build** the pages per the spec. Move the markup; don't rewrite it.
- [ ] **Step 4: Run** both suites. Expected: `OK` and all probes PASS.
- [ ] **Step 5:** Take screenshots of all three pages at 390 and 1280 and look at them. Run the privacy hook against the branch.
- [ ] **Step 6: Commit.** Show the user a preview, then ask before pushing.
