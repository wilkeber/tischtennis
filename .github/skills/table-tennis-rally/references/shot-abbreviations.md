# Shot Abbreviations (official list)

German abbreviations used as labels on ball arrows in rally diagrams.
The diagram spec parser accepts these values for the `shot` field
(case-insensitive, `Block` and `Aufschlag` included).

## Side

| Abbrev | German | English |
|---|---|---|
| `VH` | Vorhand | forehand |
| `RH` | Rückhand | backhand |

## Stroke postfix

| Postfix | German | English |
|---|---|---|
| `T` | Topspin | topspin |
| `K` | Konter | counter-drive |
| `B` | Block | block |
| `S` | Schupf | push |

The postfix is optional: plain `VH`/`RH` label a ball played on that side with
unspecified stroke type. Note: `B` as a *standalone* label means **Block**, not
backhand - use `RH` for backhand.

## Full shot names (side + postfix)

| Abbrev | German |
|---|---|
| `VHT` | Vorhand-Topspin |
| `VHK` | Vorhand-Konter |
| `VHB` | Vorhand-Block |
| `VHS` | Vorhand-Schupf |
| `RHT` | Rückhand-Topspin |
| `RHK` | Rückhand-Konter |
| `RHB` | Rückhand-Block |
| `RHS` | Rückhand-Schupf |
| `Block` | Block (side unspecified) |
| `Aufschlag` | serve (synonym of `A`) |

## Serve spin notation

A serve is always labeled `A` (Aufschlag). Optionally it is followed by a
Unicode arrow in one of 8 directions, giving the spin; `A` alone means a serve
with unspecified spin:

| Label | Spin |
|---|---|
| `A` | serve (spin unspecified) |
| `A↑` | topspin serve |
| `A↗` | topspin + sidespin serve |
| `A↖` | topspin + sidespin serve (opposite sidespin) |
| `A→` | pure sidespin serve |
| `A0` | no-spin serve |
| `A↓` | backspin serve |
| `A↘` | backspin + sidespin serve |
| `A↙` | backspin + sidespin serve (opposite sidespin) |
| `A←` | pure sidespin serve (opposite direction) |

Direction convention: the arrow points in one of 8 directions. Its **vertical
component** encodes topspin (up) vs. backspin (down); the **horizontal component**
encodes sidespin (right or left). The horizontal direction distinguishes the two
sidespin directions depending on the server's orientation; if the distinction
matters for the drill, state it in the plan text (e.g. "A↗ = Vorhand-Topspin-Aufschlag
mit Rechtsrotation").

## Extending this list

New abbreviations must be added to this file and to `KNOWN_SHOTS` in
`scripts/make_rally.py` in the same change.
