# Fill the home page from the CV: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put the CV's substance on valtas.dev's home page without putting anything private in the public repo.

**Architecture:** Static HTML/CSS. There is no build step. Add new `<section>`s with prompt headings to `index.html`. Add two small components to `site.css` and document them in the style guide. Static checks are in `tests/check_site.py` and browser probes in `tests/probes.py`.

**Tech Stack:** HTML, CSS, vanilla JS (unchanged), Python 3 stdlib tests, headless Firefox probes.

**Spec:** `docs/superpowers/specs/2026-12-18-cv-content-design.md`

## Global Constraints

- **Nothing private in any tracked file or commit message:**
  - no phone number;
  - no email except `vasili@valtas.dev`;
  - no home neighborhood or address;
  - no scout troop number or town.
- No new colors, fonts or hex values outside `:root`. Mint stays the only accent; chips are not mint.
- Every terminal-looking string sits inside `aria-hidden="true"`, with a plain `.sr-only` name beside it.
- Exactly one `.cursor` on the page (it stays on `ls projects/`).
- The page is complete without JS. New sections use no `data-type` and no stagger.
- The wording must stay faithful to the CV. The UMA project follows the CV's framing (independent, self-directed); flag this to the user for confirmation.

## Review Focus

1. Nav at 360–414px with `projects · cv · contact`: it must not overflow. The `nav-fit-*` probes cover this.
2. Dated entries at 360px: the date column must not squeeze the text unreadably. Below 48rem it stacks above the text (Task 2 CSS, checked by the screenshot in Task 3).
3. Chips wrapping: a long chip (e.g. "SCF / stability diagnostics") wraps inside the column and doesn't overflow. Covered by the `no-hscroll-360` probe in Task 2.
4. Screen readers: each new section heading reads as plain words (covered by the existing `test_prompt_headings_have_names` and `test_terminal_text_hidden_from_screen_readers`).
5. Private data sneaking in through a later edit: `test_no_private_contact_info` (Task 1) and the local pre-push hook.

---

### Task 1: Privacy guard

**Files:**
- Modify: `tests/check_site.py`
- Create (local only, never tracked): `.git/hooks/pre-push`

- [ ] **Step 1: Add `test_no_private_contact_info()` to `tests/check_site.py`.** It scans every `git ls-files` text file, skipping `.woff2` and `.png`, and fails if:
  - the file matches the phone pattern `(?<![\w.])\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?![\w.])`;
  - or the file has an email address (`[\w.+-]+@[\w-]+(\.[\w-]+)+`) whose domain is not `valtas.dev`. `users.noreply.github.com` is also allowed.

  The failure message names the file and the match.
- [ ] **Step 2: Run** `python3 -I tests/check_site.py`. Expected: `OK` (the tree is clean). Then prove that the check bites: temporarily add a fake non-valtas.dev address to a tracked file, see FAIL, and revert.
- [ ] **Step 3: Write `.git/hooks/pre-push`** (bash, executable). For each pushed range (or the full history of a new branch):
  - it greps `git log -p` and the commit metadata, case-insensitively, for the owner's literal private strings;
  - it also checks the same phone pattern as Step 1;
  - it exits 1 with the file and commit on a hit.

  The literals live only in this untracked file.
- [ ] **Step 4: Prove the hook** in a scratch clone in the session scratchpad. Commit a file containing one literal, run the hook with git's stdin protocol, and expect a block. Run it on a clean commit and expect a pass. Delete the clone.
- [ ] **Step 5: Commit** `tests/check_site.py` only.

### Task 2: Richer projects and CV sections

**Files:**
- Modify: `index.html`, `assets/css/site.css`, `docs/style-guide.md`, `tests/check_site.py`, `tests/probes.py`

- [ ] **Step 1: Update the tests first:**
  - `test_home_content`: nav anchors must be `#projects`, `#cv`, `#contact`. The section ids `projects`, `results`, `cv`, `education`, `experience`, `skills`, `honors`, `service`, `about` and `contact` must all exist. Add `test_no_thesis_numbers`: the `#projects` thesis card contains no digits except years and no `kcal`. Add the needles `"Computational Chemistry concentration"`, `"STEM Nova"` and `"TPSSh"`.
  - Probes: `.card.in` count is `7`.
  - Add the `no-hscroll-360` probe: `document.documentElement.scrollWidth <= innerWidth`.
- [ ] **Step 2: Run both suites.** Expected: `test_home_content` FAIL and the motion probes FAIL.
- [ ] **Step 3: Write the content in `index.html`:**
  - Nav: `projects`, `cv` → `#cv`, `contact`.
  - Cards:
    - thesis: the question and methods only, with no thesis numbers or findings; meta `Gaussian 16 · TPSSh · SMD · D3(BJ)`;
    - new card, "Support, not curvature", linking to `#results`;
    - UMA: geometries near DFT; reaction and spin-state energies off by ~7–17 kcal/mol, with the wrong sign; do not name the steps; frame it as an independent project;
    - Mallojjala: add `SDSC` and "manuscript in preparation";
    - new card `tooling`: "Cluster automation" (SLURM submission, checkpoint restarts, parsing Gaussian output on Spiedie);
    - keep arsenic and the `tools/` empty card.
  - New sections, in this order after `#projects`:
    - `#results`: `cat results/support-not-curvature.md` with three findings plus the MD line, an inline SVG bar chart (values from the spec, `<title>` per bar), and an sr-only `<table>`;
    - `<div id="cv">` wrapping `#education`, `#experience`, `#skills`, `#honors` and `#service`, each with an `h2.prompt` `cat <name>.txt` and an sr-only name;
    - then `#about`.
- [ ] **Step 4: Add the components to `site.css` and the style guide:**
  - `.entries`: a list of `li` with grid columns `9rem 1fr`; `.when` in mono .8rem `--mute`; the title in `--ink` 600; detail in `--soft` .95rem; it stacks to one column below 48rem;
  - `.chips`: flex-wrap, gap .4rem; `li` in mono .8rem, `--soft`, 1px `--line` border, 6px radius, padding .2rem .55rem;
  - `.skill-group` label: mono .8rem `--mute` lowercase.
- [ ] **Step 5: Update `<meta name="description">`, og:description and `sitemap.xml` lastmod** to `2026-12-18`.
- [ ] **Step 6: Run both suites.** Expected: `OK` and all probes PASS.
- [ ] **Step 7: Commit.**

### Task 3: Verify and hand over

- [ ] **Step 1: Run `bash tests/screenshots.sh`** (or headless Firefox screenshots) at 390 and 1280. Look at them.
- [ ] **Step 2: Privacy sweep.** Grep the branch's full diff and commit messages for the private literals (via the hook script) and run `test_no_private_contact_info`.
- [ ] **Step 3: Give the user a preview** (local server URL and screenshots). Ask before merging or pushing to `main`.
