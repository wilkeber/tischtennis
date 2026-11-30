# Diagram Specs

A spec describes one diagram (one rally or drill illustration). Save it as
`diagrams/specs/<name>.yaml`. It is a minimal YAML subset: 2-space indents,
`key: value` pairs, `- ` list items, `#` comments (no block scalars, no flow
syntax, no anchors). The generator validates it and prints warnings for
anything unusual.

## Top-level keys

| Key | Required | Meaning |
|---|---|---|
| `title` | no | diagram title, shown above the table and used as page name (omit or leave empty to draw without a title) |
| `layout` | no | `numbered` (default, one table) or `per-ball` (one table per ball) |
| `balls` | yes | list of ball entries (see below) |
| `targets` | no | list of target zones (see below) |

## Ball entry

| Field | Required | Meaning |
|---|---|---|
| `from` | yes | position the ball is played **from** (server position for a serve) |
| `to` | yes | position the ball is played **to** |
| `shot` | yes | shot abbreviation or serve notation (see below) |
| `repeat` | no | whole number n or `∞`; adds an `n x` suffix (e.g. `VHT 10x`) or `∞` alone for open-ended rallies (e.g. `VHB ∞`) |
| `caption` | no | per-ball layout only: replaces the default `Ball <n>` caption |

Positions are `<player>-<side>-<depth>`. `from` and `to` must be on different
halves.

Several balls may connect the same two cells (e.g. a serve and a later ball
along the same line). The rally is drawn as one continuous path: consecutive
balls share their node (ball k's end = ball k+1's start). When several path
nodes fall into the same grid cell, they are spread horizontally with
spacing `target cell width / (N + 2)` (N = nodes in that cell), so the lines
of different shots stay distinguishable while remaining connected. Serve
start nodes lie behind the baseline; they are assigned to the LANG cell of
the serving column and take part in that cell's offset computation, so a
serve and a later ball from the same cell are also separated. More than
4 nodes in one cell triggers a clutter warning. The generator also warns
when ball k+1 does not start where ball k ended - if a rally splits
(e.g. alternative variants in one diagram), prefer the per-ball layout or
separate specs.

## Positions

The table is divided into 3 columns x 3 rows per half (9 positions per player).
Player A is at the bottom, player B at the top (bird's-eye view).

Depth is **net-relative**, independent of player: **KURZ** = close to the net,
**LANG** = close to the table edge (baseline). The MITTE row lies between them.

```
        B-VH-LANG    B-MITTE-LANG    B-RH-LANG
        B-VH-MITTE   B-MITTE-MITTE   B-RH-MITTE
        B-VH-KURZ    B-MITTE-KURZ    B-RH-KURZ
        --------------------- NET ---------------------
        A-RH-KURZ    A-MITTE-KURZ    A-VH-KURZ
        A-RH-MITTE   A-MITTE-MITTE   A-VH-MITTE
        A-RH-LANG    A-MITTE-LANG    A-VH-LANG
```

**Right-handed standard**: both players right-handed, facing the net.

- A (bottom, facing up the screen) has his playing hand on the screen's right side,
  so **A-VH is the bottom-right column**, A-RH the bottom-left column.
- B (top, facing down the screen) has his playing hand on the screen's left side,
  so **B-VH is the top-left column**, B-RH the top-right column.

So A's forehand corner and B's forehand corner lie on opposite screen sides
(diagonally opposite). A forehand-to-forehand ball (A-VH -> B-VH) is therefore a
**diagonal** (cross-court) ball, while A-VH -> B-RH is a **parallel**
(down-the-line) ball along the right screen side.

Short forms: `<player>` alone (e.g. `A`) means the player's middle baseline
position; `<player>-<side>` (e.g. `A-VH`) means that column at **MITTE** depth.
Serve `from` may be given as player alone (serves from the baseline).

## Shots

See [shot-abbreviations.md](shot-abbreviations.md) for the official list. Summary:

- Side `VH`/`RH` with optional postfix `T` (Topspin), `K` (Konter), `B` (Block), `S` (Schupf): `VHT`, `RHT`, `VHB`, ...
- `Block` (side unspecified)
- `A` (serve, spin unspecified; `Aufschlag` is a synonym) or serve notation
  `A` + spin symbol: `A↑` topspin, `A↓` backspin, `A↗`/`A↖` topspin+sidespin,
  `A↘`/`A↙` backspin+sidespin, `A→`/`A←` pure sidespin. Serve arrows start
  behind the server's baseline.

## Target zones

Each entry is a grid cell to highlight as a target ("Zielbereich"), e.g. from
the trainingsplan drill "two target areas on B's half":

```yaml
targets:
  - B-VH-MITTE
  - B-RH-MITTE
```

Entries may also be written as `cell: <position>`. Highlighted with a yellow
overlay (fill #fff2cc, 70% opacity). Target zones render in both layouts.

## Example specs

Single ball (trainingsplan_vht: A plays VHT onto B's backhand, B blocks):

```yaml
title: VHT gegen Block

balls:
  - from: A-VH-LANG
    to: B-RH-MITTE
    shot: VHT
  - from: B-RH-MITTE
    to: A-VH-MITTE
    shot: Block
```

Serve + third ball attack (from "Vorhandtopspin aus dem Aufschlagspiel"):

```yaml
title: Aufschlag und dritter Ball
layout: numbered

balls:
  - from: A
    to: B-RH-KURZ
    shot: A↑
  - from: B-RH-KURZ
    to: A-VH-LANG
    shot: RHB
  - from: A-VH-LANG
    to: B-VH-LANG
    shot: VHT
```

Drill with target zones ("Vorhandtopspin mit gezielter Platzierung"):

```yaml
title: VHT Platzierung mit Zielbereichen
layout: per-ball

balls:
  - from: A-VH-LANG
    to: B-VH-MITTE
    shot: VHT
  - from: A-VH-LANG
    to: B-RH-MITTE
    shot: VHT

targets:
  - B-VH-MITTE
  - B-RH-MITTE
```

## Validation and errors

The generator prints `error: ...` and exits 1 on invalid specs (unknown fields,
unknown positions, same-half `from`/`to`, invalid layout) and `warning: ...` for
unusual but valid input (serve without spin symbol, >9 balls numbered, unknown
top-level keys). Warnings do not stop generation.
