# valtas.dev: a catalyst you can handle, on a site that's easy to get around

**Date:** 2026-12-21 · **Status:** approved in conversation

## Intent

The site is accurate and fast but not memorable. The nanotube study is told only in text and bars, section headings are shell commands a visitor has to decode, and six equal cards give nobody a place to start. The audience is anyone who visits, not only chemists.

## Approaches

1. **Evolve the Dark lab look around one interactive 3D catalyst** (picked). It shows the research finding directly and keeps the terminal style the owner likes.
2. A terminal visitors type into. Rejected by the owner: a blank prompt hides where you can go.
3. A new visual identity. More work, and it loses the terminal style.

Rendering: plain Canvas 2D. Three.js would be a large download for about 200 atoms, and a video can't be turned by hand.

## Design

- **3D catalyst** (`assets/js/catalyst.js`), on the home hero and the results page. Cobalt phthalocyanine over a carbon sheet; a five-stop slider (no support, graphene, (12,12), (8,8), (6,6)) rolls the sheet and shows the published binding energy. No in-between energies. Geometry is generated in code and labeled as idealized. Nitrate is not drawn.
- **Visible headings.** Each section keeps its prompt as a small decorative line above a plain, visible heading. On phones the prompt shortens to `~$`.
- **Projects.** Two featured cards, then the other four as `ls -l` style rows that open in place (`<details>`).
- **404** lists every page as a link.
- **Plainer intro** for people who aren't chemists.

## Constraints

Complete without JavaScript, no third-party code, no build step, reduced motion respected, no new thesis details, nothing copied from private repos.
