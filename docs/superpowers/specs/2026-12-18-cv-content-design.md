# valtas.dev: fill the home page from the CV

**Date:** 2026-12-18 · **Size:** small change · **Status:** approved in conversation

## Intent

The home page is thin: four short project cards and one line about the future. The CV has much more. Move the CV's substance onto the site so a reader (graduate admissions, prospective PhD advisors) gets the full picture without asking for a PDF.

## Goals

- Project cards carry the method and the main finding, not just the topic.
- New sections, in the existing terminal style: education, skills, experience, honors, service.
- Site and CV agree on facts.

## Non-goals

- No new pages, no build step, no new colors or fonts.
- No CV PDF on the site for now (the only copy has a phone number). *Superseded 2026-12-25: a PDF generated from the page, without the number, is at `/cv/vasili-valtas-cv.pdf`.*

## Anti-goals

- **Anything private reaching the public repo.** This is the hardest rule. No phone number, no email other than vasili@valtas.dev, no home neighborhood or address, no scout troop number or town. That applies to the page, specs, plans, tests and commit messages. Git history is permanent once pushed.
- **Getting scooped.** The thesis (Panetier group) work gets a general description only: the question, the methods, broad trends. No energies, intermediates, mechanistic findings or other results.
- Walls of text. Every new section must scan in seconds: short lines, dates in mono, one idea per line.

## Approaches

1. **Everything on the home page, more sections** (picked). One scroll, matches the current single-page design, nav jumps to sections.
2. A separate `/cv/` page. Keeps home short but splits the story and doubles the nav/test surface for little gain.
3. Only enrich the cards. Too little: skills, honors and education would still be missing.

## Design

- **Nav:** `projects · cv · contact`. `cv` jumps to the first CV section (education). The `about` link is dropped from the nav to keep it fitting at 360px; the section stays.
- **Projects (`ls projects/`):** each card gets a mono methods line.
  - Thesis card: the question and methods only (see anti-goals).
  - New card for the Computational Materials Physics project, "Support, not curvature" (CoPc on graphene and CNTs): its finding plus a link to its results section.
  - UMA card (independent): geometries close to DFT. Its reaction and spin-state energies come out with the wrong sign, off by roughly 7–17 kcal/mol. The steps and the DFT values aren't named, because they are thesis data.
  - New card for the cluster tooling (SLURM / Gaussian automation).
  - Keep the arsenic card and the `tools/` empty state.
- **Results section (`cat results/support-not-curvature.md`):**
  - A short write-up of the class project: three findings (support helps, curvature barely matters, the effect is ~1 electron of charge transfer), plus the MD bending trend.
  - One inline SVG chart: TPSSh nitrate binding free energy for bare CoPc vs the four supports. The supports are mint and bare is muted. Values are labeled, and each bar has a native `<title>` tooltip.
  - A screen-reader table with the same values.
  - The data comes from the project’s own tables (TPSSh free energies): bare +0.29, graphene +0.12, CNT(12,12) +0.12, CNT(8,8) +0.12, CNT(6,6) +0.08 eV.
  - No files or figures are copied from the project repos.
- **New sections**, each a prompt heading with a plain screen-reader name:
  - `cat education.txt`: Binghamton BS (computational chemistry concentration, May 2027), thesis title and advisor, coursework; TC3 2023–2024.
  - `cat experience.txt`: dated entries: research aide (Panetier), undergraduate researcher (Mallojjala), lab assistant (TC3).
  - `cat skills.txt`: four groups (electronic structure & HPC, ML for chemistry, programming, laboratory) as small mono chips.
  - `cat honors.txt` and `cat service.txt`: short dated lists.
  - `cat where-im-headed.txt` stays last.
- **New components** (added to the style guide): a dated entry list (date column in mono `--mute`, text in sans) and skill chips (mono, `--line` border, `--soft` text; not mint, to keep one accent).
- **Privacy guard:**
  - `tests/check_site.py` fails on any phone-number pattern or any email address other than `@valtas.dev` in tracked files.
  - A local, untracked `.git/hooks/pre-push` blocks any push whose commits contain the owner's literal private strings.

## Left to the builder

- Exact wording, kept faithful to the CV.
- Sitemap `lastmod`, meta description, and the probe/test counts that change with the new cards and nav.
