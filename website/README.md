# Scholvera — “Chroma”

A design variant of the Scholvera catalogue site. The books as *objects*: an
iridescent field, real 3D volumes, and a shelf you travel along.

## Concept

Vivid and tactile. A near-black ground lit by a drifting violet / cyan / lime /
pink field, with Bricolage Grotesque set tight for display and Space Grotesk
carrying the interface. Where the other variants render the catalogue as image
or as print, this one renders it as *product*.

## Techniques

- **Real CSS 3D books** (`book3d.js`) — not mockup images. Each volume is built
  from faces in a `preserve-3d` space: printed cover, spine, fore-edge page
  block, head and tail, plus a mirrored floor reflection that inherits the
  book's rotation so it stays correctly foreshortened. **Spine depth is derived
  from the actual page count**, so the 205pp IIT JEE volume is visibly thicker
  than the 62pp sprint workbook, and the ordering on the shelf is faithful to
  the real extents.
- **Printed spines**, modelled on the publisher's own product renders: dark
  board stock with a cylindrical shading gradient, an amber exam tab at the
  head, the title running foot-to-head, and a series accent bar. Type is
  dropped below the depth at which it would be legible — thin volumes keep the
  tab and accent alone rather than rendering 3px mush.
- **Studio lighting** — a hinge shadow at the spine edge, a sheen across the
  board, and falloff toward the fore-edge.
- **Scroll-driven shelf** — the catalogue is pinned and travels horizontally as
  you scroll, with the section's own height computed from the track's overflow
  so the mapping stays 1:1 however many volumes exist. Below 900px (or with
  reduced motion) it degrades to a native snap-scrolling rail — taking over the
  scroll on a phone is hostile.
- **Holographic cards** — cursor-tracked foil sheen plus per-axis tilt.
- Magnetic buttons, gradient-clipped animated type, morphing prism, and a
  pointer-steered hero object with idle drift.

Spine colours are keyed to the three systems and explained by a legend, so the
shelf is readable at a glance.

## Data

`data.js` holds the catalogue — ten volumes scraped from the live Pothi
listings. Cover images live in `assets/covers/`, named by SKU.

Buy links point at Pothi, which is live. Flipkart and Amazon appear as “soon”
placeholders until those marketplace URLs are supplied.

## Running it

Static — no build step.

```bash
python3 -m http.server 4192 --directory website
```

## Notes

- `overflow-x: clip` rather than `hidden` on the root: `hidden` would make it a
  scroll container and break the sticky shelf.
- Respects `prefers-reduced-motion` (field freezes, shelf becomes a rail).
- Keyboard focus visible throughout; the detail modal traps focus and closes on
  Escape. `schema.org` `ItemList`/`Book` structured data is emitted.
