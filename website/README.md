# Scholvera — “Atelier”

A design variant of the Scholvera catalogue site. Scholvera as a *press*: the
page behaves like a printed specimen sheet, and the catalogue is an index of
plates.

## Concept

Two-colour risograph. Warm paper stock, ink black, riso blue and fluorescent
orange. Enormous condensed Archivo for display, Newsreader for reading, Space
Mono for the folios and marginalia — the vocabulary of a print shop rather than
a website.

## Techniques

- **Real halftone screen** (`halftone.js`) — samples the cover bitmap and
  re-draws it as two rotated dot grids (blue at 15°, orange at 75°, so the dots
  form a rosette rather than moiré). Auto-levels the source first: these covers
  are near-black with bright type, so ink follows *luminance* and the lettering
  prints while the dark ground stays paper. Dots grow in on first view.
- **Printer’s loupe** — drag the glass across a plate to inspect the original
  artwork in full colour, the way a printer checks a proof.
- **SVG duotone separation** (`#riso` filter) — every catalogue cover is
  reduced to the same two inks via `feColorMatrix` + `feComponentTransfer`, so
  ten loud covers read as one series. Hover lifts the separation.
- Ink misregistration on the headline, letterpress paper grain, crop marks,
  drop caps, a running marquee, and a plates/ledger view toggle.

## Data

`data.js` holds the catalogue — ten volumes scraped from the live Pothi
listings. Cover images live in `assets/covers/`, named by SKU.

Buy links point at Pothi, which is live. Flipkart and Amazon appear as “soon”
placeholders until those marketplace URLs are supplied.

## Running it

Static — no build step.

```bash
python3 -m http.server 4191 --directory website
```

## Notes

- WCAG AA throughout: fluorescent orange bottoms out near 2.7:1 on cream, so a
  darker `--orange-dk` is reserved for anything at small sizes.
- Respects `prefers-reduced-motion`; the ledger view gives a non-visual reading
  of the same catalogue.
- `schema.org` `ItemList`/`Book` structured data is emitted for the catalogue.
