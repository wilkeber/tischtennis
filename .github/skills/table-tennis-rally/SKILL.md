---
name: table-tennis-rally
description: 'Draw table tennis rallies, ball exchanges and placement drills as draw.io diagrams based on the table template. Use when asked to illustrate, visualize or sketch a rally, drill, ball placement, target zones or ball paths in table tennis, or to embed such diagrams into a training plan. Keywords: rally diagram, Ballwechsel, Tischtennis, drawio, training drill, ball placement, VHT, RHT, serve, Aufschlag.'
---

# Table Tennis Rally Diagrams (draw.io)

Generate single-ball or multi-ball table tennis rally diagrams as `.drawio` files
(based on the table template) and export them to SVG for embedding in training plans.

## Conventions (fixed)

- **View**: bird's-eye view. Player A is at the **bottom**, player B at the **top**.
  Both players right-handed (standard), unless the user explicitly says otherwise.
- **Side columns (right-handed standard)**: A's forehand corner is the bottom-**right**
  grid column; A's backhand is bottom-left. B's forehand corner is the top-**left**
  column; B's backhand is top-right. (Both players face the net, so their forehand
  corners lie diagonally opposite each other on the screen.)
- **Grid**: 3 columns x 3 rows per half = 9 positions per player, addressed as
  `<player>-<side>-<depth>`, e.g. `A-VH-KURZ`, `B-RH-LANG`. Depth is net-relative:
  **KURZ** = close to the net, **LANG** = close to the table edge, for both players.
  Full naming scheme:
  [references/diagram-specs.md](./references/diagram-specs.md).
- **Arrows**: the rally is drawn as one continuous path of ball segments:
  consecutive balls share their node (ball k's end = ball k+1's start), so the
  whole ball sequence can be followed along a connected line. Each segment has
  an arrowhead at its end. Path nodes sharing a grid cell are spread
  horizontally with spacing `target cell width / (N + 2)` so the lines of
  different shots stay distinguishable. The shot label (with ball number
  prefix when there is more than one ball, e.g. `1. VHT 10x`) is rotated
  90 degrees and sits at the segment start, beside the executing player.
  `repeat: n` adds an `n x` suffix to the segment label. The generator warns
  when ball k+1 does not start where ball k ended.
- **Serve (Aufschlag) notation**: a serve is labeled `A`; it may be followed by a
  Unicode arrow pointing in one of 8 directions to indicate the spin. The vertical
  component gives topspin (up) or backspin (down), the horizontal component gives
  sidespin: `↑` topspin, `↓` backspin, `↗`/`↖` topspin+sidespin, `↘`/`↙`
  backspin+sidespin, `→`/`←` pure sidespin. Plain `A` (or `Aufschlag`) is a serve
  with unspecified spin. Serve arrows start behind the server's baseline.
- **Sequence styles**: by default one diagram with numbered arrows (`layout: numbered`).
  "per-ball" style (one small diagram per ball, laid out in a row) is supported via
  `layout: per-ball` - see [references/diagram-specs.md](./references/diagram-specs.md).

## Procedure

1. Determine what to draw from the request (rally steps, drill rules, target zones).
2. Convert the request into a diagram spec and save it under `diagrams/specs/<name>.yaml`.
   Format and all options: [references/diagram-specs.md](./references/diagram-specs.md).
   If the rally was described in prose, show the resulting spec briefly to the user
   before generating the diagram.
3. Generate the `.drawio` file:

   ```powershell
   C:\Users\Pablo\pyenvs\office3.15\Scripts\python.exe .github\skills\table-tennis-rally\scripts\make_rally.py --spec diagrams\specs\<name>.yaml --out diagrams\<name>.drawio
   ```

   Stdlib only - no packages needed (ask the user before installing anything).
4. Export SVG with the draw.io CLI (32.7.4). In PowerShell the leading `&` is required.
   `-s 0.5` exports at half size (the diagrams are generated large for
   editability and embed better at ~250 px wide):

   ```powershell
   & "C:\Program Files\draw.io\draw.io.exe" -x -f svg -s 0.5 -o diagrams\<name>.svg diagrams\<name>.drawio
   ```

   Then rotate the export 90 degrees clockwise so the portrait diagram displays
   landscape in the training plan (idempotent; the `.drawio` stays unrotated):

   ```powershell
   C:\Users\Pablo\pyenvs\office3.15\Scripts\python.exe .github\skills\table-tennis-rally\scripts\rotate_svg.py diagrams\<name>.svg
   ```

   Verify the SVG file exists after the command returns.
5. Embed the SVG in the training plan with a relative link, e.g.
   `![Rally](../diagrams/<name>.svg)`. Keep the surrounding training text in German.
6. Verify visually (open the SVG in the browser) before presenting to the user.
   If arrows are misplaced, fix the spec and re-run; do not hand-edit the generated
   `.drawio`, re-generate it instead.

## Resources

- [references/diagram-specs.md](./references/diagram-specs.md) - spec format, position
  naming, serve notation, per-ball layout, target zones.
- [references/shot-abbreviations.md](./references/shot-abbreviations.md) - official
  list of German shot abbreviations used on arrow labels.
- [scripts/make_rally.py](./scripts/make_rally.py) - the generator (stdlib only).
- [assets/tisch_template.drawio](./assets/tisch_template.drawio) - the table template,
  copied from `tisch.drawio`. Never modify this file; the generator copies its geometry.

## Notes

- Output goes to `diagrams/` in the project root; specs to `diagrams/specs/`.
- This skill's files are in English; training plans and diagram labels stay German.
- Defaults: all-black arrows, straight arrows, both styles supported. If the user asks
  for colors or curved arrows, ask before deviating from the conventions.
