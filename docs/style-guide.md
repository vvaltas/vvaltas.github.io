# valtas.dev style guide

The look is called **Dark lab**: a terminal session running inside a chemistry lab notebook. Dark graph paper, one mint accent, code-style labels, and plain readable prose. There is also a light mode, the same notebook on a light page (see [Theme](#theme)). Every page on valtas.dev, including future tools, follows this guide so the site feels like one place.

The approved reference is [`design/home-mockup.html`](design/home-mockup.html). Open it in a browser. When this guide and the mockup disagree, the mockup wins for looks and this guide wins for rules (accessibility, no-JS behavior, file layout).

## Personality

- **Terminal as decoration, not as interface.** Shell prompts (`vasili@valtas:~$ ls projects/`) label sections. They are decoration above a plain, visible heading, so nobody has to read shell to find their way, and nobody types anything. Everything reachable is a visible link.
- **Two voices.** Monospace for the "machine" layer: navigation, prompts, tags, metadata. The sans-serif is for anything a person reads as sentences.
- **One accent.** Mint is the only color (a darker teal in light mode). It marks what is alive: links, tags, the cursor, the molecule. If everything is mint, nothing is.
- **Calm by default.** Motion happens once, when the page loads. After that only the cursor blinks. The 3D model moves when someone moves it.

## Color

All colors are CSS custom properties. The dark values sit on `:root`; the light values override them (see [Theme](#theme)). Never hard-code a color (hex, `rgb()` or `rgba()`) in a component: `tests/check_site.py` fails if one appears outside the token blocks.

| Token | Dark | Light | Use |
|---|---|---|---|
| `--bg` | `#0a0f14` | `#f5f8fa` | Page background |
| `--surface` | `#101820` | `#ffffff` | Inputs; the opaque card color |
| `--card-bg` | `rgba(16,24,32,.85)` | `rgba(255,255,255,.85)` | Cards: the surface at 85% over the grid |
| `--line` | `#1e2a36` | `#d3dce3` | Borders, dividers, nav underline, chart gridlines |
| `--grid` | `#141d26` | `#e5ecf0` | Graph-paper lines |
| `--grid-hot` | `#24384a` | `#c3d3dd` | Graph-paper lines inside the mouse glow |
| `--name` | `#ffffff` | `#0a0f14` | The `h1` name only: a step beyond `--ink` |
| `--ink` | `#e6eef5` | `#0f1a24` | Headings, card titles |
| `--soft` | `#a9bccb` | `#3b4d5c` | Body text, descriptions |
| `--mute` | `#6f8597` | `#5a6c7b` | Metadata, nav links, prompt commands, the reference bar |
| `--mint` | `#4fe0b5` | `#00775a` | Accent: links, tags, prompt user, cursor, molecule, result bars |
| `--mint-dim` | `rgba(79,224,181,.14)` | `rgba(0,119,90,.14)` | Hover and focus rings |
| `--glow` | `rgba(79,224,181,.35)` | `rgba(0,119,90,.3)` | Card hover shadow |
| `--halo` | `#4fe0b5` | `#4fe0b5` | The molecule's blurred halo (bright mint in both: on a light page it reads as a soft glow) |
| `--dial` | `0deg` | `180deg` | Rotation of the theme toggle's half-filled dial |

The light accent keeps mint's hue (about 165°) but is dark enough to read on white: `#4fe0b5` on the light page would be 1.56:1. The token is still called `--mint` in both themes.

**Contrast (WCAG 2.x), checked by `test_contrast` for both themes.** Every text color must reach 4.5:1 on the page, on the opaque surface, and on a card (`--card-bg` over `--bg`), and button text (`--bg`) must reach 4.5:1 on the accent.

| Text | Dark: bg / surface / card | Light: bg / surface / card |
|---|---|---|
| `--name` | 19.2 / 17.9 / 18.1 | 18.0 / 19.2 / 19.1 |
| `--ink` | 16.4 / 15.3 / 15.5 | 16.5 / 17.6 / 17.4 |
| `--soft` | 9.8 / 9.2 / 9.3 | 8.2 / 8.7 / 8.7 |
| `--mute` | 5.0 / 4.7 / 4.7 | 5.1 / 5.4 / 5.4 |
| `--mint` | 11.6 / 10.8 / 10.9 | 5.2 / 5.6 / 5.5 |
| `--bg` on `--mint` (buttons, the Co label) | 11.6 | 5.2 |

`--line`, `--grid` and `--grid-hot` are for decoration only, never for text.

## Type

| Role | Font | Size / weight |
|---|---|---|
| Name (`h1`) | Schibsted Grotesk | `clamp(3rem, 7vw, 5rem)`, 700, line-height 1, letter-spacing −0.035em, `--name` |
| Lede under the name | Schibsted Grotesk | 1.25rem, 400, line-height 1.55, `--soft`, max 32rem wide |
| Card title (`h3`) | Schibsted Grotesk | 1.125rem, 700, `--ink` |
| Body | Schibsted Grotesk | 1.0625rem (17px), 400, line-height 1.6, `--soft` |
| Card description | Schibsted Grotesk | 0.95rem, line-height 1.5, `--soft` |
| Nav | Mono | 0.875rem (0.8rem on phones), `--mute`; the home link is `--mint`, 600 |
| Page title (`h1.title`) | Schibsted Grotesk | `clamp(2.25rem, 5vw, 3.25rem)`, 700, letter-spacing −0.03em, `--ink` |
| Section title (`h2.title`) | Schibsted Grotesk | 1.75rem (1.5rem on phones), 700, `--ink` |
| Prompt (above a title) | Mono | 0.875rem, 400; user part `--mint`, command `--mute` |
| Eyebrow (`// computational chemistry`) | Mono | 0.875rem, `--mint` |
| Tag (`RESEARCH`) | Mono | 0.75rem, 600, uppercase, letter-spacing 0.06em, `--mint` |
| Metadata (`honors thesis · Panetier group`) | Mono | 0.8rem, `--mute`, items separated by ` · ` |

- **Sans:** Schibsted Grotesk (SIL OFL 1.1), variable weight 400–900.
- **Mono:** JetBrains Mono (SIL OFL 1.1), weights 400 and 600, subset to Latin plus the symbols the site uses. A character outside the subset falls back to the system mono: re-subset if a page needs one.
- Both are self-hosted as `.woff2` files in `assets/fonts/`, loaded with `font-display: swap`. No Google Fonts and no third-party requests.
- Fallback stacks: `system-ui, sans-serif` and `ui-monospace, SFMono-Regular, Menlo, monospace`.

Write in sentence case. Prompts and nav are lowercase, like real shell commands.

## Layout

- Content column: `max-width: 68rem`, centered, side padding `2rem` (1.25rem on phones).
- Background: a 28px graph-paper grid of 1px `--grid` lines, fixed to the viewport, so it doesn't scroll with the page.
- Sections are separated by a 1px `--line` top border and 3rem of vertical padding.
- Home hero: two columns, text and 3D catalyst, equal width, with a 3rem gap and 3.5rem of vertical padding.
- Card grid: 2 columns, 1rem gap.
- **Breakpoints:**
  - `48rem`: one column everywhere. The catalyst sits under the text, and prompts shorten to `~$`.
  - `26rem` (416px): the home link shortens to `~/` so the nav fits on one line. Below `22rem` (352px) the links also sit closer together.

## Components

### Nav
`~/valtas.dev` on the left goes to the home page; it carries `aria-label="valtas.dev home"` because it shortens to `~/` on small phones. Links on the right: `projects`, `tools`, `cv`, `contact`. `tools` goes to `/tools/` and `cv` to `/cv/`. On the home page `projects` and `contact` are `#projects` and `#contact`; on every other page they are `/#projects` and `/#contact`. On hover a link turns `--ink`, and a mint `./` fades in before it. There's a 1px `--line` rule under the nav. The current page's link carries `aria-current="page"`: `--ink` with a mint underline. The same nav appears on every page; on tool pages the home link still reads `~/valtas.dev`.

### Prompt heading
```html
<p class="prompt" aria-hidden="true"><span class="ps"><span class="who">vasili@valtas:</span>~$</span> <span class="cmd">ls projects/</span><span class="cursor"></span></p>
<h2 class="title">Projects</h2>
```
- **The plain name is the heading.** The prompt above it is decoration: `aria-hidden`, so screen readers hear only "Projects". The same rule applies to the eyebrow and the footer's `$ mail`: terminal text is hidden from screen readers.
- A page has one `h1` (`h1.title`, or the name on the home page); sections use `h2.title`.
- `.ps` is mint and the command is `--mute`. Below 48rem `.who` is hidden, leaving `~$`.
- The command is `inline-block`, so a short command moves to its own line as a whole instead of splitting at a hyphen. A command that may be longer than a phone line (the 404 page's path) adds `.wraps`: it wraps like text and the cursor stays right after its last character.
- The `.cursor` block is 0.6em × 1.15em, mint, and blinks four times (1.05s each, `step-end`), then stays solid: nothing may blink for more than 5 seconds (WCAG 2.2.2).
- **Only one cursor per page.** It sits on the most important prompt: `ls projects/` on the home page, and the tool's own prompt on a tool page.

### Card
- Background `--surface` at 85% opacity, a 1px `--line` border, 10px radius, padding 1.4rem × 1.5rem.
- Contents, top to bottom: tag, title, one- to three-sentence description, then the metadata line. An optional second metadata line (`.meta.stack`) lists methods or tools; it sits 0.2rem under the first.
- **Hover (linked cards only):**
  - the border turns mint;
  - the card lifts 3px;
  - it gains a glow: `0 0 0 1px var(--mint-dim), 0 10px 30px -10px var(--glow)`.
- **The link line (`.go`):** a card that links somewhere ends with a mint line saying what the click gives, such as "See the results →". It is always visible, since touch screens have no hover; on hover the arrow moves 4px. A card without a link has no arrow and no hover effect, and is a `<div>`, not an `<a>`.
- **Full-width card (`.card.span`):** spans both columns, for an odd card out.
- **Empty-state card** (`.card.empty`): a dashed border, a transparent background, and no hover effect. The styles exist, but the home page doesn't use one: there is no `tools/` placeholder.
- **Static card (`.card.static`):** a card that holds a form or a result rather than pointing somewhere, such as a tool's input card. It looks like a card at rest but has no hover effect: no lift, no glow, no mint border.

### Project rows (`.rows`)
The projects below the featured cards, set like an `ls -l` listing. Each is a native `<details>`: the `summary` holds a mono file name (`aria-hidden`), an `h3`, a one-line `.sum` that says in plain words what the project is, a `.when` date and a mint `+` that becomes `−` when open. The body (`.more`) carries the full text and metadata. It works without JavaScript. On phones the file name sits above the title.

### 3D catalyst (`[data-catalyst]`, home and results pages)
`assets/js/catalyst.js` fills the element with a canvas, a slider, view buttons and a readout. A page that uses it loads the script with `defer` and an `onerror` that adds `html.no-catalyst`. `data-more` adds a link to the write-up; `.wide` puts the controls beside the picture.
- **What it shows:** cobalt phthalocyanine 3.35 Å above a carbon sheet 25.56 Å wide, which closes exactly at (6,6). Geometry is generated, idealized and labeled so. Bonds are plain sticks and hydrogens are left out. Nitrate is never drawn.
- **In words first:** the panel opens by saying that the green molecule is the catalyst and that nitrate isn’t drawn. "Drag to turn" sits in the picture’s corner until the first drag. Ticks use plain names (flat, wide tube, medium, narrow); the note gives the (n,m) name.
- **The dots (`.levels`):** the five energies as dots on stems above their stops, on a scale from 0 at the slider to 0.3 eV. Never join them with a line. They are clickable, `aria-hidden`, and the selected one is mint.
- **Five stops only,** one per computed support, with the energies in the results page's table (`test_catalyst` compares them). Never show an in-between energy.
- **The bend:** the molecule's arms tilt by the mean dome angle from molecular dynamics, drawn 4× larger (`EXAGGERATE`), and the panel says so. The readout always shows the true angle. The (8,8) tube had no such run: it reads "not run", and its drawn bend is labeled a guess.
- **Drawing:** Canvas 2D, sorted by depth. The molecule is `--mint`, carbon is `--mute` and fades with distance, and each line has a `--bg` edge so nearer bonds pass in front. Colors come from the tokens and follow the theme.
- **Controls:** drag to turn (on touch, a one-finger drag that starts on the picture only turns the model; swipes outside it scroll the page, and pinch still zooms), `top`, `side` and `angled` buttons for people who can't drag, and a native range input whose `aria-valuetext` carries the values and the note. The active view button has `aria-pressed` and a mint border until the model is dragged. On tablets the picture and controls sit side by side. On the results page the matching bar's label turns mint.
- **Motion:** changes take 550ms, or none with reduced motion. It never spins by itself and draws only when something changes.
- **Space:** the CSS holds the controls' height before the script runs (`catalyst-no-jump` probes). If you change the panel's text, run them.
- Without the script, home shows the SVG molecule below and the results page shows its chart. Print does the same.

### Molecule (home page only)
- The 3D catalyst's starting picture: it draws itself, then hands over to the canvas from the same viewpoint.
- The cobalt phthalocyanine skeleton in mint: 3.5px round-capped bonds, dashed 2px Co–N bonds, and N labels on `--bg` circles. Co is a solid mint circle with `--bg` text.
- It's inline SVG with `role="img"` and an `aria-label`.
- A blurred `--halo` (r 60, blur 18px) sits behind the Co. It stays bright mint in light mode, where it reads as a soft glow; the bonds and Co follow `--mint`, so they turn teal.

### Dated entries (`.entries`)
For education, experience, selected projects, honors and service. An `<ol class="entries">` of `<li>`: a `.when` span, then a block with an `h3` and short `<p>`s. An `h3` may be a link (e.g. to a results page); it is styled like a link in prose.
- Two columns: 9.5rem for `.when` (mono 0.8rem, `--mute`), then the text. The `h3` is sans 1.0625rem 700 `--ink`; lines below are 0.95rem `--soft`.
- Below 48rem the date stacks above the text.
- One idea per line. If an entry needs a paragraph, it's a project card instead.

### Skill chips (`.chips`)
Groups of short labels under a mono `h3` (0.8rem, `--mute`, lowercase). Each chip: mono 0.8rem, `--soft` text, 1px `--line` border, 6px radius. **Chips are never mint**: there can be many of them, and mint marks what is alive. Two groups per row, one on phones.

### Results chart (`.chart`)
A horizontal bar chart built from HTML, not SVG, so its labels stay readable on phones.
- Each `.row` has a label, a `.track` and a value. The bar width comes from `--v` against the axis maximum in the CSS (0.3 for the current chart; change both together).
- Bars are 14px tall with a 4px rounded end. Mint is the result; `.bar.ref` (`--mute`) is the reference to compare against.
- Gridlines are 1px `--line` at each tick, and tick labels sit under the track.
- The bars are `aria-hidden`. A `<table>` with a caption, inside a `.sr-only` `<div>`, carries the same numbers for screen readers. Never put `.sr-only` on the table itself: tables ignore its 1px width and widen the page on phones. Each row's `title` gives a native hover tooltip.
- A `figcaption` (sans 0.85rem `--mute`) states the method and what the reader should and shouldn't take from the numbers.

### Distribution chart (`.chart.md`)
One histogram per support on a shared axis, for the molecular dynamics results. Same rows, labels and `figcaption` as the results chart.
- Bars are shares of real simulation frames in 1° bins, as inline SVG with a `<title>` tooltip each; never draw a smoothed or made-up curve. An `--ink` line marks the mean, and the row's value repeats it.
- A `.sr-only` table carries the means and standard deviations. The axis (−5° to 16°) is set in the CSS and the SVG `viewBox`; change both together.
- Charts open with a `.chart-name` in plain words.

### Line plot (`.plot`)
For a line on a scientific axis, as in the gallium oxide review. The SVG holds only lines (`preserveAspectRatio="none"`, `non-scaling-stroke`); every label is HTML placed with `--x` and `--y` in percent, so text stays readable on phones. Mint is the main line, `--mute` the comparison, a thin `--ink` line a threshold. Solid means measured, dashed (`.est`) means estimated; the caption says where each comes from. Lines are labeled at their ends, so there is no legend. A `.sr-only` table carries the numbers.

### Theme
Light or dark is chosen in this order:
1. **A stored choice.** The nav toggle saves `light` or `dark` in `localStorage` under `theme`.
2. **The OS.** With no stored choice, `prefers-color-scheme: light` shows the light page and anything else shows dark. This is pure CSS, so it works with JavaScript off.

How it is built:
- **Tokens.** Dark on `:root`. Light in three identical blocks: `:root[data-theme="light"]` (the toggle), `@media (prefers-color-scheme: light) { :root:not([data-theme="dark"]) }` (the OS) and `@media print { :root }` (paper). Change all three together; `test_light_tokens_match` fails if they differ or if a dark token has no light value. Each theme sets `color-scheme`, so form controls and scrollbars match.
- **No flash.** An inline script in `<head>`, after the theme-color metas and before the stylesheet, copies the stored choice onto `<html data-theme>`, sets both theme-color metas to that theme's color (so a phone's browser bar matches from the first frame), and adds `html.theme-js`. It is identical on every page (`test_theme_prepaint`):
  ```html
  <script>try{const t=localStorage.getItem('theme');if(t==='light'||t==='dark'){document.documentElement.dataset.theme=t;const c=document.querySelector('meta[name="theme-color"][media*="'+t+'"]');if(c){const bg=c.content;for(const m of document.querySelectorAll('meta[name="theme-color"]'))m.content=bg}}}catch(e){}document.documentElement.classList.add('theme-js')</script>
  ```
- **The toggle** is the last item in the nav's `.links`, the same on every page:
  ```html
  <button class="theme" type="button" aria-label="Switch between light and dark mode"><span aria-hidden="true"></span></button>
  ```
  It is a half-filled circle drawn in CSS (JetBrains Mono has no `◐`), `--mute` like the nav links, `--ink` on hover, and it turns half a turn (`--dial`) when the theme changes. `assets/js/theme.js` handles the click and keeps the name saying what a click will do ("Switch to light mode" / "Switch to dark mode", also shown as a tooltip). It uses the shared `:focus-visible` ring.
- **No dead button.** The toggle is `display: none` unless `html.theme-js` is set. The `theme.js` tag's `onerror` removes that class again.
- **Print.** Printing always uses the light page: browsers drop backgrounds, so dark-mode text would be pale on white paper. The `@media print` block also hides the toggle, the graph paper and the halo, stops all motion, and keeps the chart's bars on paper (`print-color-adjust: exact`).
- **CV on paper.** The CV prints as a two-page letter-size document: `.cv` rules in the `@media print` block drop the prompts, nav and footer, and a `.print-only` letterhead adds the name and email. `cv/vasili-valtas-cv.pdf` is that same layout. After any CV edit run `node tests/cv_pdf.js`; `test_cv_pdf` fails if the PDF is out of date. It carries only what the page says, so no phone number.
- **Browser color.** Two `<meta name="theme-color">` tags, one per `prefers-color-scheme`, each equal to that theme's `--bg`. After an explicit choice, both are set to the chosen theme's `--bg`: by the pre-paint script for a stored choice, and by `theme.js` on a click.

### Links in prose
Mint text with a 1px underline, always: color alone doesn’t mark a link (WCAG 1.4.1). On hover the text and line turn `--ink`. Keyboard focus shows a 2px mint outline with a 3px offset (`:focus-visible`), on every interactive element.

### Forms (for tools)
- Inputs: `--surface` background, 1px `--line` border, 8px radius, mono text in `--ink`, 0.7rem × 0.9rem padding.
- Focus: the border turns mint, plus a `0 0 0 3px var(--mint-dim)` ring.
- Labels use mono, 0.8rem, `--mute`, lowercase.
- Primary button: mint background, `--bg` text, mono 500, 6px radius.
- The form and its result sit in a `.card.static`, so the card doesn't lift under the pointer while someone types. The key number is in mono, 1.5rem, `--ink`.

### Large text and high contrast
- The nav, view buttons and readouts wrap when the browser’s text size is raised (`big-text` probes, 200%).
- In forced-colors mode the browser drops backgrounds, so bars, dots, lines and the slider use system colors there.

## Motion

Everything uses the easing `cubic-bezier(.2,.7,.2,1)` unless noted.

**Home page load sequence:**

| t (ms) | What happens |
|---|---|
| 0 | Molecule starts. The Co pops in at 100ms (350ms, overshoot easing `cubic-bezier(.3,1.6,.5,1)`). Each bond grows from its end nearest the Co to its far end. Each bond takes 420ms and starts at `200 + 7 × distance-from-Co` ms, so the drawing spreads outward. |
| 0 | `// computational chemistry` types out, about 38ms per character with a small random jitter. |
| 0 | At the same time, project cards appear one at a time, 110ms apart, each fading up 10px over 450ms. The last card is in by about 1.1s, so a reader who scrolls straight down never meets an empty grid. |
| 500+ | The N atoms pop in one at a time, 60ms apart (350ms each, overshoot easing). |
| ~1600 | The dashed Co–N bonds fade in (500ms). The halo brightens once, from 12% to 35% over 3s. |
| ~2100 | The 3D canvas replaces the drawing and tilts over 1.4s while the carbon sheet fades in. Using a control earlier hands over at once. |
| eyebrow done + 500 | `ls projects/` types out, about 85ms per character. |
| ~4200 | The cursor stops blinking and stays solid. |

**With the mouse:**
- Graph-paper lines within 260px of the mouse brighten to `--grid-hot`. This is done with a radial mask that follows the pointer; there is no animation loop, just a CSS variable updated on `pointermove`. Only a mouse triggers it (`pointerType === 'mouse'`). On touchscreens the grid stays plain.

**Hover:** 200–250ms transitions on color, border, shadow and transform.

**Rules:**
1. **The page is complete without JavaScript.** All text is in the HTML. Hiding things before they animate (`opacity: 0` on cards, empty typed text) applies only under an `html.js` class, which the script adds. Without JS, the visitor sees the finished page.
2. **`prefers-reduced-motion: reduce` turns all motion off.** The page shows its finished state: the cursor is shown without blinking, and the molecule's halo shows at a steady 25%.
3. **The load sequence runs once per page view.** It is not replayed on scroll and has no replay button (that button exists only in the mockup). A page that opens in a background tab, or goes to the background mid-sequence, jumps to its finished state, because browsers throttle timers there.
4. **Typing never blocks reading.** Text that is typed is short labels only, never paragraphs. The name and intro are visible from the first frame. The project cards are all in within about a second, while the prompts are still typing, and the typing settles in about 3.5 seconds. Typing speeds are the approved mockup's, with its random per-character jitter; keep to them rather than slowing them down. One typed label gets at most 1.6s at its nominal speed (`TYPE_BUDGET` in `site.js`, about 2.2s with jitter): longer text, like a long 404 path, types faster. Every current prompt fits the budget at its own speed.
5. **Tool pages are quieter.** Their prompt types out and the cursor blinks. There is no molecule and no staggered cards.

## Files

```
index.html               home page: hero, projects, where I'm headed, contact
cv/index.html            CV: education, experience, selected projects, skills, honors, service
results/<name>/index.html  one page per results write-up (e.g. support-not-curvature)
reviews/<name>/index.html  one page per literature review, laid out like a results page
assets/css/site.css      every token and component in this guide
assets/js/site.js        typing, cursor, card stagger, mouse glow, molecule animation
assets/js/catalyst.js    the 3D catalyst (home and results pages)
assets/js/theme.js       the light/dark toggle (the OS default needs no JS)
assets/fonts/            schibsted-grotesk.woff2, jetbrains-mono-*.woff2 (+ OFL license files)
assets/og.png            1200×630 share preview image
tools/index.html         the tools page: one card per tool
tools/<name>/index.html  one folder per tool
valence/index.html       forwards /valence to /Valence/, which the separate Valence repository serves
CNAME                    valtas.dev
```

Every page links `site.css`, `site.js` and `theme.js`, and carries the theme pre-paint script and both theme-color metas in its `<head>` (copy them from the template). A tool may add its own `tool.js` in its folder; the template's `tool.js` script tag is commented out, so uncomment it only when the file exists. Nothing on the site needs a build step: what is in the repo is what is served.

## Secondary pages (CV, results)

They copy the home page's `<head>`: their own title (`<Name> · Vasili Valtas`), description, canonical URL and og tags; the shared `og.png`; the theme script and metas. They have the same nav (theme toggle included) and the same `$ mail` footer.
- They open with a `section.page-head` holding a prompt and an `h1.title`. The prompt types out and carries the page's one cursor.
- A short lede follows.
- On a results page the `h1` is the short title and the lede says what the study asks. Prose cites papers with a `https://doi.org/...` link (the only off-site URL the checks allow, and only as an `<a href>`). Before the methods line comes a `.prose.limits` paragraph that opens with **Limitations.**
- A results page ends with an "All projects" link back to the home page's projects.
- Add every new page to `sitemap.xml`, the 404 page's list and to `PAGES` in `tests/check_site.py`.

## Adding a tool

1. Copy `tools/_template/index.html` to `tools/<name>/index.html`. Use a lowercase, hyphenated name; it becomes the URL `valtas.dev/tools/<name>`.
2. Set the `<title>`, the description, and the prompt (`vasili@valtas:~$ ./<name>`).
3. Build the tool from the form and card components above.
4. Add a card for it to `tools/index.html` and to the home page's projects grid, with the tag `tool` (or `game`) and a link to the tool, and list it on the 404 page.
5. Add the tool's URL to `sitemap.xml` (with today's date as `lastmod`), and update the home page's `lastmod` too.
