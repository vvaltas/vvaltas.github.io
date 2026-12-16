# valtas.dev: personal site redesign

**Status:** awaiting Vasili's approval · 2026-12-15

## Intent

valtas.dev is Vasili's own home on the web: one place for him and everything he makes. Today that's his chemistry research. Later it will include tools people can use, such as calculators. It isn't aimed at a single audience. The test is whether he's proud to show it to anyone, family included.

The site should feel like *him*: a computational chemist who writes code. The approved look ("Dark lab") is a terminal session inside a lab notebook, with motion that makes the first visit feel alive.

## Current state

- The domain is live. valtas.dev is served by GitHub Pages from `main` of the public `vvaltas/vvaltas.github.io` repo, with HTTPS enforced and the domain verified.
- The live `index.html` is a placeholder.
- Vasili wrote a one-page portfolio (`~/Downloads/index.html`): a light-blue design with the same content used below. This redesign replaces its look and keeps its words.
- The approved reference mockup is `docs/design/home-mockup.html`.

## Goals

1. A home page that matches the approved mockup: Dark lab style, with the full motion sequence.
2. A structure where adding a tool means adding a folder (`tools/<name>/`) and one card on the home page, with no other changes.
3. A shared stylesheet and script, so tool pages match automatically.
4. It looks right and works on phones, tablets and desktops.
5. It's complete and readable with JavaScript off and with reduced motion on.

## Non-goals

- A blog, Markdown posts or a CMS.
- Detail pages for each research project (for now).
- Any actual tools. This work only makes room for them, with a template.
- Analytics, cookies, contact forms or comments.
- A light mode.

## Anti-goals (it has failed if…)

- **Motion gets in the way of reading.** If someone has to wait for text, or the animation replays and distracts, it has failed.
- **Without JS, or with reduced motion, the page is blank or half-hidden.**
- **It looks broken or cramped on a phone.**
- **It makes third-party requests.** That rules out Google Fonts, CDNs and trackers.
- **Adding a tool means editing several files, or needs a build step.**

## Constraints

- **GitHub Pages, static files only, served from the repo root on `main`.**
- **Jekyll is on by default.** A `_config.yml` must exclude `docs/`, `README.md` and `.superpowers/`, so they aren't published. Folders starting with `_` (like `tools/_template/`) are never published, which is intended.
- **`.dev` sites only work over HTTPS** (browsers enforce it). All asset URLs are relative or root-relative.
- **The `CNAME` file must stay** in the repo root, containing `valtas.dev`.

## Approaches considered

1. **Plain HTML in this repo, with folders for tools and a shared CSS/JS file (chosen).** There's no build step, and the repo is exactly what is served. Vasili's existing page is already hand-written HTML, so it carries over directly. The cost is a few lines of repeated boilerplate (the nav and footer) on each page.
2. **A static site generator (Jekyll or Astro).** Layouts would be written once, but it adds a tool to learn and a build that can break, and the existing page would have to be reworked into templates. It doesn't pay off for a home page plus a handful of tools.
3. **A separate repo per tool**, served at `valtas.dev/<repo>`. This is good for isolating a large tool, but too much overhead for small ones. It remains available later for any tool that outgrows a folder, and it is compatible with option 1.

Claude recommended option 1, and Vasili handed over the how. Vasili picked the visual direction himself, choosing "Dark lab" (B) over "Clean and bright" and "Editorial" after seeing all three as mockups. He approved the motion mockup as it is.

## Decided by Vasili

- **Look:** Dark lab, exactly as in `docs/design/home-mockup.html`.
- **Motion:**
  - the molecule draws itself;
  - the eyebrow types out;
  - `ls projects/` types out, followed by a blinking block cursor;
  - the cards appear one by one;
  - the grid glows around the mouse;
  - hover effects on cards and the nav.
- **Content:** the words from his `index.html`: the intro, two current research projects, two earlier projects, "where I'm headed", and the email address.

## Claude's calls (correct any of these)

- **Nav:** `projects`, `about`, `contact`. The mockup said `research`, but research now lives inside the projects grid, so `about` points at the "where I'm headed" section instead.
- **Project cards:** the four research and earlier-work cards don't link anywhere yet. They show the hover glow but no arrow. Descriptions use Vasili's own words from his original page, at most two sentences each, keeping details like the advisor credit (Prof. Julien Panetier) and "on a team". Where the mockup's shorter text drops a detail, his words win.
- **Load timing:** copied from the approved mockup, so the last card settles at about 4.5s. The name and intro are readable instantly, so nothing important waits on the animation.
- **Going live:** the redesign is built on a `redesign` branch and previewed locally first. It goes live (merged to `main`) only when Vasili says so, after email forwarding works.
- **The `tools/` empty-state card** stays until the first tool exists.
- **Mono font:** JetBrains Mono, self-hosted. The mockup fell back to whatever monospace font the machine had.
- **The embedded font moves to a file.** Schibsted Grotesk moves from base64 inside the HTML to `assets/fonts/`, so it's downloaded once and cached across pages.
- **Favicon:** the existing V-in-a-circle mark, recolored to mint on `--bg`.
- **Share preview:** a 1200×630 `og.png` showing the name, the eyebrow and the molecule on the grid, plus `og:image` and `twitter:card` meta tags.
- **Page title:** "Vasili Valtas, computational chemistry", as in his page. The description comes from his page too.
- **A 404 page** in the same style: `vasili@valtas:~$ cd <path>` followed by `no such file or directory` and a link home.
- **A tool template** at `tools/_template/index.html`. It isn't published; it's the starting point for new tools.

## Left to the builder

- How the CSS and JS are organized inside `site.css` and `site.js`, as long as every token and rule in the style guide holds.
- How the `og.png` is produced. A headless-browser screenshot of a purpose-made page is fine.
- The exact wording of trimmed card descriptions, as long as the meaning is preserved.

## Delivery

1. Build on the `redesign` branch. GitHub Pages serves `main`, so nothing on the branch is public.
2. Vasili previews the real site locally on phone-width and desktop views, and signs off.
3. Vasili turns on Porkbun email forwarding and confirms a test mail to `vasili@valtas.dev` arrives.
4. Merge to `main` on Vasili's go-ahead. Then check `https://valtas.dev` loads the new site over HTTPS, and that `/does-not-exist` shows the 404 page.

## Open items outside the build

- **Email:** `vasili@valtas.dev` has no mail records yet. Vasili needs to turn on Porkbun email forwarding before the site goes live; until then, mail to that address bounces.

## Reference

- Style guide: `docs/style-guide.md`. This holds the colors, type, components, motion timings and rules.
- Mockup: `docs/design/home-mockup.html`.
