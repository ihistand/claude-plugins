# STL Generator Toolkit

Generate 3D-printable STL files for woodworking jigs and fixtures, and for replacement
parts modeled from a measured original, with [build123d](https://github.com/gumyr/build123d). Ships the **stl-generator** skill,
tested ready-made scripts, and a print-readiness check that refuses an STL that would
misprint (a part floating above the bed, an invalid shape, a part too big for the bed).

The skill is a copy of the canonical one in
[ihistand/claude-skills](https://github.com/ihistand/claude-skills/tree/main/stl-generator),
synced by `scripts/sync-skills.sh`. Its `SKILL.md` and `references/` hold the design
rules, clearances, and build123d patterns.

## What's included

| Command | Makes |
|---|---|
| `/stl-circle-jig <outer> [inner]` | A router circle-cutting trammel for discs and rings (lampshade rings, round frames). Pivot holes are offset for the bit so circles come out at the size asked for; the plate takes your router's sub-base screw pattern. |
| `/stl-angle-wedge <angle>` | An angle wedge at an exact angle, printed on its side so the slope is traced in XY rather than stair-stepped by layers. |
| `/stl-spacing-block <height>` or `--set 5,10,15,20` | Spacing and setup blocks with flat measuring faces, engraved labels, and finger scallops; sets lay out to fit the bed. |
| `/stl-generate <description>` | Any custom jig: uses a ready script when one fits, otherwise designs one, as an editable SolidCraft design when SolidCraft is installed or in build123d when it is not. Also re-exports a design you edited. |

The skill also triggers on its own when you ask for a jig, or for a replacement part copied from a measured original. Its `threaded_globe.py` builds a replacement threaded light globe (a sphere on a threaded collar) from caliper measurements: split into two halves that print with supports only inside, plus a collar-only test piece to check the thread fit first.

## Editing a custom jig

With [SolidCraft](https://solidcraft.io) installed, a custom jig comes as two files: the STL, and a `.sc`
design whose sizes are named parameters.

1. Open the `.sc` file in SolidCraft and change a parameter, such as the hole spacing.
2. Save it.
3. Ask Claude to re-export it, or run `/stl-generate <file>.sc`.

The new STL goes through the same print check. If the edited jig would misprint, for example because it
no longer fits the bed, the old STL stays and Claude tells you why.

## Requirements

- [uv](https://docs.astral.sh/uv/) (recommended): the commands run
  `uv run --with build123d python ...`, which fetches build123d on first use and works
  with any Python version. Without uv, `pip install build123d` into a venv.
- [SolidCraft](https://solidcraft.io) (optional, free): makes custom jigs editable. Nothing to set up
  beyond installing the app; without it, custom jigs are built with build123d.
- A slicer for your printer. The default bed is an **Elegoo Neptune 4 Pro**
  (220 x 220 x 260 mm usable); every script takes `--bed XxYxZ` for another printer.

## Installation

```bash
/plugin marketplace add ihistand/claude-plugins
/plugin install stl-generator-toolkit@ihistand
```

For development, from a local clone:

```bash
/plugin marketplace add /path/to/claude-plugins
/plugin install stl-generator-toolkit@ihistand
```

## Layout

```
stl-generator-toolkit/
├── .claude-plugin/plugin.json
├── commands/                      # the four slash commands above
└── skills/stl-generator/          # synced from ihistand/claude-skills; don't edit here
    ├── SKILL.md
    ├── references/                # printer_specs, build123d_patterns, solidcraft_jigs, shelf_pin_guide.json
    └── scripts/                   # circle_cutting_jig, angle_wedge, spacing_block, threaded_globe, solidcraft_jig, printcheck
```
