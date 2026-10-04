# apps/web/src/styles

`global.css` is the whole visual system for the MS2 frontend. It's plain CSS (see `docs/product/ui-decisions.md`), ported from the earlier Antagonist MVP so the new UI keeps that look: Geist type, a quiet monochrome palette, thin borders, generous whitespace, and muted verdict colors.

Rules:

- Verdict and status colors are always paired with a symbol and a text label (REQ-NFR-008).
- `fixture` mode has its own dashed, warm-tinted treatment (`.fixture-banner`, `.fixture-tag`), so synthetic output can't be mistaken for real evidence (REQ-UI-003).
- Add styles here only for components that actually exist on the page.
