# valtas.dev style guide

The look is called **Dark lab**: a terminal session running inside a chemistry lab notebook. Dark graph paper, one mint accent, code-style labels, and plain readable prose. Every page on valtas.dev, including future tools, follows this guide so the site feels like one place.

The approved reference is [`design/home-mockup.html`](design/home-mockup.html). Open it in a browser. When this guide and the mockup disagree, the mockup wins for looks and this guide wins for rules (accessibility, no-JS behavior, file layout).

## Personality

- **Terminal as decoration, not as interface.** Shell prompts (`vasili@valtas:~$ ls projects/`) label sections. They are headings in disguise. Nobody types anything.
- **Two voices.** Monospace for the "machine" layer: navigation, prompts, tags, metadata. The sans-serif is for anything a person reads as sentences.
- **One accent.** Mint is the only color. It marks what is alive: links, tags, the cursor, the molecule. If everything is mint, nothing is.
- **Calm by default.** Motion happens once, when the page loads. After that only the cursor blinks and the molecule's glow breathes.

## Color

All colors are CSS custom properties on `:root`. Never hard-code a hex value in a component.

| Token | Value | Use |
|---|---|---|
| `--bg` | `#0a0f14` | Page background |
| `--surface` | `#101820` | Cards, inputs (used at 85% opacity over the grid) |
| `--line` | `#1e2a36` | Borders, dividers, nav underline |
| `--grid` | `#141d26` | Graph-paper lines |
| `--grid-hot` | `#24384a` | Graph-paper lines inside the mouse glow |
| `--ink` | `#e6eef5` | Headings, card titles |
| `#ffffff` | | The `h1` name only |
| `--soft` | `#a9bccb` | Body text, descriptions |
| `--mute` | `#6f8597` | Metadata, nav links, prompt commands |
| `--mint` | `#4fe0b5` | Accent: links, tags, prompt user, cursor, molecule |
| `--mint-dim` | `rgba(79,224,181,.14)` | Hover rings |

Contrast (WCAG): ink 16.4:1, soft 9.8:1, mint 11.6:1, mute 5.0:1 on the background and 4.7:1 on cards. All pass AA for body text. `--line` (1.3:1) is for decoration only, never for text.

The site is dark only. There is no light mode.

## Type

| Role | Font | Size / weight |
|---|---|---|
| Name (`h1`) | Schibsted Grotesk | `clamp(3rem, 7vw, 5rem)`, 700, line-height 1, letter-spacing −0.035em, white |
| Lede under the name | Schibsted Grotesk | 1.25rem, 400, line-height 1.55, `--soft`, max 32rem wide |
| Card title (`h3`) | Schibsted Grotesk | 1.125rem, 700, `--ink` |
| Body | Schibsted Grotesk | 1.0625rem (17px), 400, line-height 1.6, `--soft` |
| Card description | Schibsted Grotesk | 0.95rem, line-height 1.5, `--soft` |
| Nav | Mono | 0.875rem (0.8rem on phones), `--mute`; the home link is `--mint`, 600 |
| Prompt (section heading) | Mono | 1rem, 400; user part `--mint`, command `--mute` |
| Eyebrow (`// computational chemistry`) | Mono | 0.875rem, `--mint` |
| Tag (`RESEARCH`) | Mono | 0.75rem, 500, uppercase, letter-spacing 0.06em, `--mint` |
| Metadata (`honors thesis · Panetier group`) | Mono | 0.8rem, `--mute`, items separated by ` · ` |

- **Sans:** Schibsted Grotesk (SIL OFL 1.1), variable weight 400–900.
- **Mono:** JetBrains Mono (SIL OFL 1.1), weights 400, 500 and 600.
- Both are self-hosted as `.woff2` files in `assets/fonts/`, loaded with `font-display: swap`. No Google Fonts and no third-party requests.
- Fallback stacks: `system-ui, sans-serif` and `ui-monospace, SFMono-Regular, Menlo, monospace`.

Write in sentence case. Prompts and nav are lowercase, like real shell commands.

## Layout

- Content column: `max-width: 68rem`, centered, side padding `2rem` (1.25rem on phones).
- Background: a 28px graph-paper grid of 1px `--grid` lines, fixed to the viewport, so it doesn't scroll with the page.
- Sections are separated by a 1px `--line` top border and 3rem of vertical padding.
- Home hero: two columns, text 1.2fr and molecule 1fr, with a 3rem gap. Padding is 5rem top and 4.5rem bottom.
- Card grid: 2 columns, 1rem gap.
- **Breakpoints:**
  - `48rem`: one column everywhere. The molecule sits under the text, max 17rem wide.
  - `23rem` (368px): the home link shortens to `~/` so the nav fits on one line.

## Components

### Nav
`~/valtas.dev` on the left goes to the home page; it carries `aria-label="valtas.dev home"` because it shortens to `~/` on small phones. Links on the right: `projects`, `cv`, `contact`. `cv` goes to `/cv/`. On the home page `projects` and `contact` are `#projects` and `#contact`; on every other page they are `/#projects` and `/#contact`. On hover a link turns `--ink`, and a mint `./` fades in before it. There's a 1px `--line` rule under the nav. The same nav appears on every page; on tool pages the home link still reads `~/valtas.dev`.

### Prompt heading
```html
<h2 class="prompt"><span class="sr-only">Projects</span><span aria-hidden="true"><span class="ps">vasili@valtas:~$</span> <span class="cmd">ls projects/</span><span class="cursor"></span></span></h2>
```
- **Screen readers hear the plain name, not the terminal.** The `.sr-only` span holds a normal heading ("Projects"). Everything terminal-looking (the prompt, the command, the cursor) sits inside `aria-hidden="true"`. This keeps headings readable and stable while text types. The same rule applies to the eyebrow, the footer's `$ mail`, and any typed text: decoration is hidden, and a plain `.sr-only` equivalent is provided.
- It is a real `h2` (or `h1` on a page whose only heading it is), so screen readers and search engines see a section heading.
- `.ps` is mint and the command is `--mute`.
- The `.cursor` block is 0.6em × 1.15em, mint, and blinks on a 1.05s `step-end` loop.
- **Only one cursor per page.** It sits on the most important prompt: `ls projects/` on the home page, and the tool's own prompt on a tool page.

### Card
- Background `--surface` at 85% opacity, a 1px `--line` border, 10px radius, padding 1.4rem × 1.5rem.
- Contents, top to bottom: tag, title, one- to three-sentence description, then the metadata line. An optional second metadata line (`.meta.stack`) lists methods or tools; it sits 0.2rem under the first.
- **Hover:**
  - the border turns mint;
  - the card lifts 3px;
  - it gains a glow: `0 0 0 1px var(--mint-dim), 0 10px 30px -10px rgba(79,224,181,.35)`.
- **The `→` arrow:** cards that link somewhere also show it in the top-right corner on hover. It slides in 6px. Cards without a link get the hover glow but no arrow, and they are a `<div>`, not an `<a>`.
- **Empty-state card:** a dashed border, a transparent background, and no hover effect. It's used for `tools/` until the first tool exists.

### Molecule (home page only)
- The cobalt phthalocyanine skeleton in mint: 3.5px round-capped bonds, dashed 2px Co–N bonds, and N labels on `--bg` circles. Co is a solid mint circle with `--bg` text.
- It's inline SVG with `role="img"` and an `aria-label`.
- A blurred mint halo (r 60, blur 18px) sits behind the Co.

### Dated entries (`.entries`)
For education, experience, honors and service. An `<ol class="entries">` of `<li>`: a `.when` span, then a block with an `h3` and short `<p>`s.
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
- The bars are `aria-hidden`. A `.sr-only` `<table>` with a caption carries the same numbers for screen readers. Each row's `title` gives a native hover tooltip.
- A `figcaption` (sans 0.85rem `--mute`) states the method and what the reader should and shouldn't take from the numbers.

### Links in prose
Mint text with no underline at rest. A 1px mint underline appears on hover. Keyboard focus shows a 2px mint outline with a 3px offset (`:focus-visible`), on every interactive element.

### Forms (for tools)
- Inputs: `--surface` background, 1px `--line` border, 8px radius, mono text in `--ink`, 0.7rem × 0.9rem padding.
- Focus: the border turns mint, plus a `0 0 0 3px var(--mint-dim)` ring.
- Labels use mono, 0.8rem, `--mute`, lowercase.
- Primary button: mint background, `--bg` text, mono 500, 6px radius.
- Results appear in a card. The key number is in mono, 1.5rem, `--ink`.

## Motion

Everything uses the easing `cubic-bezier(.2,.7,.2,1)` unless noted.

**Home page load sequence:**

| t (ms) | What happens |
|---|---|
| 0 | Molecule starts. The Co pops in at 100ms (350ms, overshoot easing `cubic-bezier(.3,1.6,.5,1)`). Each bond grows from its end nearest the Co to its far end. Each bond takes 420ms and starts at `200 + 7 × distance-from-Co` ms, so the drawing spreads outward. |
| 0 | `// computational chemistry` types out, about 38ms per character with a small random jitter. |
| 500+ | The N atoms pop in one at a time, 60ms apart (350ms each, overshoot easing). |
| ~1600 | The dashed Co–N bonds fade in (500ms). After that the halo breathes between 12% and 35% opacity on a 6s loop, indefinitely. |
| eyebrow done + 500 | `ls projects/` types out, about 85ms per character. |
| + 250 | Project cards appear one at a time, 110ms apart, each fading up 10px over 450ms. |

**Always on:**
- The cursor blinks.
- Graph-paper lines within 260px of the mouse brighten to `--grid-hot`. This is done with a radial mask that follows the pointer; there is no animation loop, just a CSS variable updated on `pointermove`. Only a mouse triggers it (`pointerType === 'mouse'`). On touchscreens the grid stays plain.

**Hover:** 200–250ms transitions on color, border, shadow and transform.

**Rules:**
1. **The page is complete without JavaScript.** All text is in the HTML. Hiding things before they animate (`opacity: 0` on cards, empty typed text) applies only under an `html.js` class, which the script adds. Without JS, the visitor sees the finished page.
2. **`prefers-reduced-motion: reduce` turns all motion off.** The page shows its finished state: the cursor is shown without blinking, and the molecule's halo shows at a steady 25%.
3. **The load sequence runs once per page view.** It is not replayed on scroll and has no replay button (that button exists only in the mockup).
4. **Typing never blocks reading.** Text that is typed is short labels only, never paragraphs. The name and intro are visible from the first frame. The full sequence, including the last project card, settles in about 4.5 seconds. That's the approved mockup's timing, with its random per-character jitter; keep to it rather than slowing it down.
5. **Tool pages are quieter.** Their prompt types out and the cursor blinks. There is no molecule and no staggered cards.

## Files

```
index.html               home page: hero, projects, where I'm headed, contact
cv/index.html            CV: education, experience, skills, honors, service
results/<name>/index.html  one page per results write-up (e.g. support-not-curvature)
assets/css/site.css      every token and component in this guide
assets/js/site.js        typing, cursor, card stagger, mouse glow, molecule animation
assets/fonts/            schibsted-grotesk.woff2, jetbrains-mono-*.woff2 (+ OFL license files)
assets/og.png            1200×630 share preview image
tools/<name>/index.html  one folder per tool
CNAME                    valtas.dev
```

Every page links `site.css` and `site.js`. A tool may add its own `tool.js` in its folder. Nothing on the site needs a build step: what is in the repo is what is served.

## Secondary pages (CV, results)

They copy the home page's `<head>`: their own title (`<Name> · Vasili Valtas`), description, canonical URL and og tags; the shared `og.png`. They have the same nav and the same `$ mail` footer.
- They open with a `section.page-head` holding an `h1` prompt. It types out and carries the page's one cursor.
- A short lede follows.
- A results page ends with a `cd ~/projects` link back to the home page's projects.
- Add every new page to `sitemap.xml` and to `PAGES` in `tests/check_site.py`.

## Adding a tool

1. Copy `tools/_template/index.html` to `tools/<name>/index.html`. Use a lowercase, hyphenated name; it becomes the URL `valtas.dev/tools/<name>`.
2. Set the `<title>`, the description, and the prompt (`vasili@valtas:~$ ./<name>`).
3. Build the tool from the form and card components above.
4. On the home page, add a card to the `ls projects/` grid with the tag `tool` and a link to the tool. Remove the `tools/` empty-state card once the first tool exists.
5. Add the tool's URL to `sitemap.xml` (with today's date as `lastmod`), and update the home page's `lastmod` too.
