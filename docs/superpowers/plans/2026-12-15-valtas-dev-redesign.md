# valtas.dev Dark lab redesign: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the placeholder valtas.dev page with the approved Dark lab home page, plus a shared stylesheet and script, a 404 page, a tool template, a favicon and a share image. Everything is built on the `redesign` branch and is not live until Vasili says go.

**Architecture:** Static files served by GitHub Pages from the repo root, with no build step. Every page links one stylesheet (`assets/css/site.css`) and one script (`assets/js/site.js`). The script only adds motion: every page is complete as plain HTML.

**Tech Stack:** HTML, CSS, vanilla JS (ES2020, no libraries), self-hosted WOFF2 fonts. Tests are a stdlib-only Python checker plus headless Firefox screenshots.

**Spec:** `docs/superpowers/specs/2026-12-15-valtas-dev-design.md`, and `docs/style-guide.md` (all tokens, sizes and timings). The visual reference is `docs/design/home-mockup.html`. Where the mockup and the style guide's *rules* disagree (no-JS behavior, prompt as `h2`, arrows only on linked cards, reduced motion), the style guide wins. For looks and timing, the mockup wins.

## Global Constraints

- No third-party requests: no Google Fonts, CDNs or analytics. The only absolute URLs allowed are `https://valtas.dev/...` (canonical and og tags) and `mailto:`.
- No build step. What's in the repo is what's served.
- `CNAME` stays in the repo root, containing exactly `valtas.dev`.
- `_config.yml` must exclude `docs`, `tests`, `README.md` and `.superpowers` from publishing.
- Hex colors appear in `site.css` only inside `:root`. Components use `var(--…)`.
- Every page is complete with JS off. Pre-animation hiding applies only under `html.js`.
- `prefers-reduced-motion: reduce` shows the finished state with no motion. The cursor is solid and the halo is a steady 25%.
- One `.cursor` per page.
- Copy is Vasili's own words from `~/Downloads/index.html`, at most two sentences per card, keeping the advisor credit (Prof. Julien Panetier) and "on a team".
- Nav labels: `projects`, `about`, `contact`. The home link is `~/valtas.dev`, which becomes `~/` below `23rem`.
- Breakpoints: `48rem` (one column) and `25rem` (short home link).
- Mobile must look good at 360px and 390px wide: nothing overflows sideways, nothing is clipped, and every tap target is at least 24px high.

## Review Focus

1. **Narrow phones (360px):** the nav, prompt and card titles must fit with no sideways scroll. The long prompt `vasili@valtas:~$ ls projects/` must not overflow. → screenshot checks in Task 6, plus the CSS `overflow-wrap` rule in Task 2.
2. **JS disabled:** all cards, typed labels, molecule bonds and atoms must be visible. → `test_hiding_only_under_js` (Task 2) and the no-JS screenshots (Task 6).
3. **Reduced motion:** the finished state, with the halo visible and the cursor solid. → `test_reduced_motion_block` (Task 2) and the reduced-motion screenshots (Task 6).
4. **Touch devices:** no stuck hover lift after a tap, and no grid glow. → hover styles wrapped in `@media (hover:hover)` (Task 2); the glow only for `pointerType === 'mouse'` (Task 3).
5. **Unknown URL:** `valtas.dev/nope` shows the styled 404 page, with working asset paths from any depth. → root-relative asset URLs, checked by `test_root_relative_assets` (Task 1).

---

## File map

| File | Responsibility |
|---|---|
| `_config.yml` | Jekyll exclusions |
| `assets/fonts/schibsted-grotesk.woff2`, `jetbrains-mono-{400,500,600}.woff2`, `OFL-*.txt` | Self-hosted fonts and their licenses |
| `assets/css/site.css` | Fonts, tokens, layout, components, motion states |
| `assets/js/site.js` | `html.js` flag, typing, card stagger, mouse glow, molecule animation |
| `index.html` | Home page content and markup |
| `404.html` | Not-found page |
| `tools/_template/index.html` | Starting point for tools (never published) |
| `assets/og.png` | 1200×630 share image |
| `tests/check_site.py` | Static checks (stdlib only) |
| `tests/screenshots.sh` | Headless Firefox screenshots: widths × {finished, no-JS} |

---

### Task 1: Fonts, Jekyll config and the static checker

**Files:**
- Create: `_config.yml`, `assets/fonts/*`, `tests/check_site.py`

**Interfaces:**
- Produces:
  - `python3 -I tests/check_site.py` runs every check and exits non-zero on any failure, printing `FAIL <name>: <reason>` for each one and `OK <n> checks` when all pass.
  - Later tasks add checks as functions named `test_*` in the same file. Each takes no arguments and raises `AssertionError`. The runner collects them in definition order.

- [ ] **Step 1: Write the checker with these first tests**
  - `test_cname`: `CNAME` content stripped == `valtas.dev`.
  - `test_config_excludes`: `_config.yml` contains `exclude:` and each of `docs`, `tests`, `README.md`, `.superpowers`.
  - `test_fonts`: each of the 4 `.woff2` files starts with bytes `wOF2`, and `OFL-schibsted-grotesk.txt` and `OFL-jetbrains-mono.txt` exist.
  - `test_root_relative_assets`: in every published `*.html` (all HTML outside `docs/`, `tests/`, `.superpowers/`, and folders starting with `_`), every `href`/`src` that points at `assets/` starts with `/assets/`.
  - `test_no_third_party`: in every published HTML and CSS file, every `http(s)://` URL's host is `valtas.dev`.

  Parse HTML with `html.parser.HTMLParser`.
- [ ] **Step 2: Run it.** Run `python3 -I tests/check_site.py`. Expected: FAIL for config and fonts.
- [ ] **Step 3: Add the files.**
  - `_config.yml`: an `exclude:` list containing `docs`, `tests`, `README.md`, `.superpowers`.
  - Schibsted Grotesk: decode the base64 WOFF2 from line 15 of `~/Downloads/index.html` into `assets/fonts/schibsted-grotesk.woff2`.
  - JetBrains Mono: download v2.304 from `https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip` into a fresh scratch directory. Copy `fonts/webfonts/JetBrainsMono-{Regular,Medium,SemiBold}.woff2` to `jetbrains-mono-{400,500,600}.woff2`, and copy `OFL.txt` to `OFL-jetbrains-mono.txt`.
  - Write `OFL-schibsted-grotesk.txt` with the SIL OFL 1.1 text and the copyright line `Copyright 2022 The Schibsted Grotesk Project Authors (https://github.com/schibsted/schibsted-grotesk)`.
- [ ] **Step 4: Run it.** Expected: `OK 5 checks`. The asset and third-party checks pass trivially on the current placeholder.
- [ ] **Step 5: Commit** with the message `Add fonts, Jekyll exclusions and site checker`.

### Task 2: `site.css`

**Files:**
- Create: `assets/css/site.css`
- Modify: `tests/check_site.py`

**Interfaces:**
- Produces: these class names and structures, which later tasks' HTML and JS use:

  | Selector | What it's for |
  |---|---|
  | `.wrap` | Content column |
  | `nav.site`, `.home`, `.home span`, `.links a` | Site nav |
  | `header.hero`, `.eyebrow`, `.lede` | Home hero |
  | `svg.mol` (`.bonds`, `.bond`, `.coord`, `.atom`, `.co`, `.halo`) | Molecule |
  | `section` | Page sections |
  | `h2.prompt`, `.ps`, `.cmd`, `.cursor` | Prompt heading |
  | `.grid`, `.card`, `a.card`, `.card .tag`, `.card h3`, `.card p`, `.card .meta`, `.card .arrow`, `.card.empty`, `.card.in` | Project cards |
  | `.about` | About section |
  | `footer.site` | Footer |
  | `.field`, `label`, `input`, `select`, `button.primary`, `.result` | Tool forms |

  Root state: `html.js` means the script is running. Under `html.js` only, the script reveals with `.in`.

- [ ] **Step 1: Add the CSS tests**
  - `test_tokens`: `:root` defines `--bg:#0a0f14`, `--surface:#101820`, `--line:#1e2a36`, `--grid:#141d26`, `--grid-hot:#24384a`, `--ink:#e6eef5`, `--soft:#a9bccb`, `--mute:#6f8597`, `--mint:#4fe0b5`, `--mint-dim:rgba(79,224,181,.14)`. Ignore whitespace when matching.
  - `test_hex_only_in_root`: with the `:root{…}` block removed, the rest of the file matches no `#[0-9a-fA-F]{3,8}\b`, except the `h1` rule's `#fff`. Allow exactly that one.
  - `test_hiding_only_under_js`: every rule that contains `opacity:0` or `stroke-dashoffset:1` has a selector starting with `.js `.
  - `test_reduced_motion_block`: there is an `@media (prefers-reduced-motion:reduce)` block. It sets `animation:none` and `transition:none`, and sets `.halo` opacity to `.25`.
  - `test_hover_guarded`: every `:hover` selector appears inside an `@media (hover:hover)` block.
- [ ] **Step 2: Run them.** Expected: FAIL, because the file is missing.
- [ ] **Step 3: Write `site.css`.**
  - Port the mockup's CSS, renaming selectors to the interface above. Apply every value in the style guide's Color, Type, Layout and Components sections.
  - The two `@font-face` rules point at `/assets/fonts/`, with `font-display:swap`. Schibsted uses a weight range of `400 900`.
  - Add `overflow-wrap:anywhere` on `.prompt` and `.card h3`.
  - Nav links get `padding:.5rem 0`, so tap targets are at least 24px.
  - Under `max-width:48rem`: hero and grid go to one column, `.mol` is at most 17rem wide, `.wrap` padding is 1.25rem, nav font is .8rem, and link margins are .8rem.
  - Under `max-width:25rem`: `.home span{display:none}`.
  - Form styles follow the guide's "Forms (for tools)" section.
- [ ] **Step 4: Run the checks.** Expected: `OK 10 checks`.
- [ ] **Step 5: Commit** with the message `Add Dark lab stylesheet`.

### Task 3: `site.js`

**Files:**
- Create: `assets/js/site.js`
- Modify: `tests/check_site.py`

**Interfaces:**
- Consumes: the Task 2 class names.
- Produces: page behavior driven by markup only, with no per-page JS:
  - `[data-type]`: the element's existing text is typed out, at the ms per character given by `data-speed` (default 40). Elements type in document order, 500ms apart.
  - `.grid[data-stagger]`: once typing finishes, after 250ms, each `.card` child gets `.in`, 110ms apart.
  - `svg.mol`: if present, it runs the molecule sequence.
  - `document.documentElement.classList.add('js')` is the first statement, so pre-animation hiding happens before the first paint (load the script with `defer`, and put the class-add in an inline `<script>` in `<head>`: `document.documentElement.classList.add('js')`).

- [ ] **Step 1: Add the JS tests**
  - `test_js_syntax`: `node --check assets/js/site.js` exits 0. Skip with a note if `node` is missing.
  - `test_js_mouse_only`: the source contains `pointerType` and `'mouse'`.
  - `test_js_reduced_motion`: the source contains `prefers-reduced-motion`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Write `site.js`.** Timings come from the style guide's Motion table. Use the mockup's `type`, `wait` and `play` logic, with these differences:
  - Typing reads the target text from the element (it stores `textContent`, clears it, then retypes it), so no copy lives in JS.
  - The jitter is `speed + Math.random()*speed*.8`, as in the mockup.
  - Under reduced motion, nothing is cleared or hidden: the script returns after adding nothing else.
  - The molecule bond-splitting comes from the mockup. Each `M…L…` subpath becomes a `line.bond` with `pathLength=1`, starting at the end nearest the Co. The bond delay is `200 + 7×r` ms over 420ms. The Co pops at 100ms. N atoms pop at `500 + i×60` ms. The coord bonds fade in at 1600ms. The halo breathes from 1700ms (`.12`↔`.35` over 6000ms, alternating, infinitely).
  - The mouse glow is set on `pointermove` when `e.pointerType === 'mouse'`. It sets `--mx`/`--my` on `body`.
  - There is no replay button.
- [ ] **Step 4: Run the checks.** Expected: `OK 13 checks`.
- [ ] **Step 5: Commit** with the message `Add motion script`.

### Task 4: Home page

**Files:**
- Modify: `index.html` (full replacement)
- Modify: `tests/check_site.py`

**Interfaces:**
- Consumes: Task 2 classes and Task 3 data attributes.

- [ ] **Step 1: Add the page tests**
  - `test_pages_link_shared_assets`: every published page has `<link rel="stylesheet" href="/assets/css/site.css">` and `<script src="/assets/js/site.js" defer>`.
  - `test_one_cursor`: every published page has exactly one `.cursor`.
  - `test_cards`: every `a.card` contains `.arrow`, and every non-anchor `.card` has none.
  - `test_home_content`: `index.html` contains:
    - `Vasili Valtas`;
    - `Prof. Julien Panetier`;
    - `on a team`;
    - `mailto:vasili@valtas.dev`;
    - `<link rel="canonical" href="https://valtas.dev/">`;
    - nav hrefs `#projects`, `#about` and `#contact`;
    - section ids `projects`, `about` and `contact`.
  - `test_meta`: `index.html` has `og:title`, `og:description`, `og:url`, `og:image` = `https://valtas.dev/assets/og.png`, and `twitter:card` = `summary_large_image`.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Write `index.html`.**
  - Structure:
    - nav;
    - hero: eyebrow `// computational chemistry` with `data-type data-speed="38"`, the `h1`, the lede, and the molecule SVG from the mockup;
    - `section#projects`: `h2.prompt`, whose `.cmd` reads `ls projects/` with `data-type data-speed="85"`, then the `.cursor`. Below it, `.grid[data-stagger]` holding four `div.card`s and the `tools/` empty card;
    - `section#about.about`: `h2.prompt` with `.cmd` reading `cat where-im-headed.txt` (not typed), then his paragraph;
    - `footer#contact.site`: `$ mail` and the mailto link.
  - Copy all wording from `~/Downloads/index.html`. The four cards are:
    - Nitrate reduction on cobalt phthalocyanine
    - Benchmarking UMA
    - Diazonium coupling mechanisms
    - Low-cost arsenic testing

    Each has the tag, title, description and meta line (` · ` separated), built from his original metadata.
  - `<head>`:
    - title `Vasili Valtas, computational chemistry`, with the description from his page;
    - `theme-color` `#0a0f14`;
    - the og and twitter tags;
    - the favicon as an inline SVG data URI: his V-in-circle mark, with the circle fill `%230a0f14`, a 1.5px `%234fe0b5` stroke ring, and a mint `V`.
- [ ] **Step 4: Run the checks.** Expected: `OK 18 checks`.
- [ ] **Step 5: Commit** with the message `Build Dark lab home page`.

### Task 5: 404 page, tool template and share image

**Files:**
- Create: `404.html`, `tools/_template/index.html`, `assets/og.png`
- Modify: `tests/check_site.py`

- [ ] **Step 1: Add the tests**
  - `test_404`: `404.html` contains `no such file or directory` and an `href="/"`.
  - `test_og_png`: `assets/og.png` starts with the PNG signature. Its IHDR width and height are 1200 and 630.
  - `test_template_exists`: `tools/_template/index.html` exists, and contains `vasili@valtas:~$ ./` and `<!-- TOOL: -->` marker comments.
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Build them.**
  - `404.html`: the nav, then one section with `h2.prompt` whose `.cmd` reads `cd <span id="path"></span>` (typed), plus the cursor. Below that, `bash: no such file or directory` in mono `--mute`, and a link `cd ~` to `/`. A 3-line inline script fills `#path` from `location.pathname`. Without JS it reads `cd this page`.
  - `tools/_template/index.html`: the nav, then an `h2.prompt` with `./tool-name`, one `.card` containing an example `.field` with a label and an input, a `button.primary`, and a `.result`. Mark every spot to edit with `<!-- TOOL: … -->`.
  - `assets/og.png`: write a throwaway `og.html` (outside the repo) that shows the hero on the grid at 1200×630, using the repo's `site.css` through a `file://` path. Screenshot it with headless Firefox (`--window-size=1200,630`) under reduced motion, so it's the finished state.
- [ ] **Step 4: Run the checks.** Expected: `OK 21 checks`.
- [ ] **Step 5: Commit** with the message `Add 404 page, tool template and share image`.

### Task 6: Mobile and cross-mode verification

**Files:**
- Create: `tests/screenshots.sh`

**Interfaces:**
- Produces: `bash tests/screenshots.sh <out-dir>`.
  - It serves the repo root with `python3 -m http.server` on a free port, so root-relative `/assets/` paths work.
  - It screenshots `/` and `/nope.html` at widths 360, 390, 768 and 1280, in two modes:
    - `done`: reduced motion, i.e. the finished state;
    - `nojs`: `javascript.enabled=false`.
  - Each mode uses a fresh Firefox profile whose `user.js` sets `ui.prefersReducedMotion` to 1 (for `done`) or `javascript.enabled` to false (for `nojs`).
  - The server doesn't do the 404 fallback, so it shoots `/404.html` directly.
  - It writes `<page>-<mode>-<width>.png` and stops the server on exit.

- [ ] **Step 1: Write the script and run it** into the session scratchpad.
- [ ] **Step 2: Inspect every screenshot.** All of these must hold:
  - no horizontal overflow or clipped text;
  - the nav is on one line;
  - the molecule is fully visible and centered;
  - the cards are visible in both modes;
  - the cursor is visible;
  - the 404 page is styled;
  - the 360px nav shows `~/`.
- [ ] **Step 3: Fix and repeat.** Fix any failure in `site.css` or `index.html`, then rerun from Step 1 until clean. Also run `python3 -I tests/check_site.py` (expected: `OK 21 checks`).
- [ ] **Step 4: Check the live motion.** Run one normal-mode (JS on, motion on) screenshot at 390px and one at 1280px, then check that no JS error text appears. Then start `python3 -m http.server` from the repo root for Vasili to preview the real motion in his own browser on desktop and phone-width, and hand him the URL.
- [ ] **Step 5: Commit** with the message `Add screenshot checks`.

Going live (merging to `main`) is outside this plan. It follows the spec's Delivery section, on Vasili's go-ahead.
