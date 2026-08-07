# Scholvera — “Observatory”

A design variant of the Scholvera catalogue site. Preparation framed as
celestial navigation: the aspirant charts a position, and each workbook is an
instrument for the ascent.

## Concept

Dark-field observatory. Deep navy void, brand amber, a cold cyan counterpoint.
High-contrast display serif (Fraunces, with its `SOFT` and `WONK` axes dialled
in) set against monospace data labels, so the page reads like a measuring
instrument rather than a storefront.

## Techniques

- **WebGL nebula** (`nebula.js`) — a hand-written fragment shader: domain-warped
  fBm cloud, three-depth procedural starfield with per-star twinkle, dithered to
  kill banding in the dark gradients. Pauses when scrolled out of view.
- **Orbital mechanics** (`orbits.js`) — a canvas overlay where each examination
  is an inclined ellipse and each volume a body travelling it, with depth-cued
  opacity, trailing arcs, and labels that search candidate angles so they always
  land on-screen.
- Cursor reticle, scroll-progress hairline, staggered reveals, animated counters.
- Cover art is scrimmed into the dark field and lifts to full colour on hover,
  so ten loud covers read as one calm grid.

## Data

`data.js` holds the catalogue — ten volumes scraped from the live Pothi
listings (title, subtitle, price, extent, ISBN, SKU, product URL) plus brand,
series and roadmap copy. Cover images are in `assets/covers/`, named by SKU.

Buy links point at Pothi, which is live. Flipkart and Amazon are shown as
“soon” placeholders until those marketplace URLs are supplied.

## Running it

Static — no build step.

```bash
python3 -m http.server 4190 --directory website
```

## Notes

- Respects `prefers-reduced-motion`: the shader freezes on a fixed frame, orbits
  stop, and reveals resolve instantly.
- WCAG AA on body copy; keyboard focus is visible throughout; the detail sheet
  traps focus and closes on Escape.
- `schema.org` `ItemList`/`Book` structured data is emitted for the catalogue.
