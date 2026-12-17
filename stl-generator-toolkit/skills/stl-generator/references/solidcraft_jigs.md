# Custom Jigs as SolidCraft Designs

[SolidCraft](https://solidcraft.io) is a free parametric CAD app. When it is installed, build a
custom jig with `scripts/solidcraft_jig.py`, so the user gets a design they can change
(`.sc`) as well as the STL. Tested on SolidCraft 0.67.

## The commands

```bash
python scripts/solidcraft_jig.py find                      # path and version; exit 1 if not installed
python scripts/solidcraft_jig.py build jig.json -o my_jig  # writes my_jig.sc and my_jig.stl
python scripts/solidcraft_jig.py inspect my_jig.sc         # parameters, size of each part, every hole
python scripts/solidcraft_jig.py open my_jig.sc            # show it to the user in SolidCraft
python scripts/solidcraft_jig.py export my_jig.sc          # after an edit: a new my_jig.stl
```

Run them with `uv run --with build123d`, like the other scripts. `build` and `export` take
`--bed XxYxZ`. `build` will not replace an existing `.sc`, which may hold the user's edits, without
`--force`, and then keeps the earlier one as `my_jig.sc.bak` (then `.bak2`, and so on).

## The command file

`{"commands": [{"command": ID, "params": {...}}, ...]}`, run in order. Start from
`references/shelf_pin_guide.json`, a complete jig: a plate with a fence and a row of guide holes.
Write the file to a temporary folder. After the build the `.sc` is the only source.

- **Model in print orientation, from z = 0 up**, as for build123d. A jig with a fence prints with
  its plate on the bed and the fence pointing up, so it needs no supports.
- **Give every size the user may change a name and a comment**, with `parameters.add`. The comment
  is what they see in SolidCraft.
- **Write everything else as an expression** of those names. A plain number stays where it is when a
  parameter changes.
- **Name every feature**, and give the first solid a `body_name`. Otherwise it is `Body1`.
- **A jig can have several parts**, such as a guide and a loose end stop. Give each its own
  `body_name`, start it with `"operation":"new"`, and lay them out on the bed with a gap.

## Recipes

Lengths are in mm. `L`, `W`, `T`, `slot_l` and `slot_w` are parameters.

```json
{"command":"solid.box","params":{"length":"L","width":"W","height":"T","name":"Plate","body_name":"Jig"}}
{"command":"solid.fillet","params":{"edges":[[0,0,4],[120,0,4],[120,60,4],[0,60,4]],"radius":"5 mm","name":"Corners"}}
{"command":"solid.box","params":{"corner":["10 mm","10 mm","T - 3 mm"],"length":"20 mm","width":"W - 20 mm","height":"3 mm","operation":"cut","name":"Pocket"}}
{"command":"solid.hole","params":{"position":["L - 12 mm","W/2","T"],"direction":[0,0,-1],"diameter":"4.3 mm","type":"counterbore","cb_diameter":"8 mm","cb_depth":"4 mm","name":"Screw"}}
```

A slot needs a sketch:

```json
{"command":"sketch.create","params":{"plane":"XY","name":"SlotSketch"}}
{"command":"sketch.slot.center_to_center","params":{"p0":["L/2 - slot_l/2","W/2"],"p1":["L/2 + slot_l/2","W/2"],"width":"slot_w"}}
{"command":"sketch.finish","params":{}}
{"command":"solid.extrude","params":{"distance":"T","operation":"cut","name":"Slot"}}
```

Fillet edges are picked with plain numbers: a point on each edge at the starting sizes (here 120 x 60 x 8).
They follow the part afterwards.

For anything else, with the path that `find` prints:
`<cli> skill solidcraft-modeling reference.md` is the full guide for the installed version, and
`<cli> commands --id solid.hole` gives one command's parameters.

## Traps

- **A box sits by its corner**, not its center, unless you pass `center`. build123d is the other way round.
- **A hole that breaks through an edge is cut, but missing from the hole list, with no warning.** The
  print check passes it too. Always compare the hole count with the number you expect.
- **A pocket or slot that misses the part**, or a feature that is suppressed or rolled back, still
  exports. `build`, `inspect` and `export` print a `warning:` line for each.
- **A misspelled parameter is refused**, and the message names it. Nothing is written.

## Check that it can be edited

Before handing it over, change each main parameter once on a copy, then measure the copy:

```bash
<cli> run --in my_jig.sc --param "pitch=25 mm" --save /tmp/copy.sc --quiet
python scripts/solidcraft_jig.py inspect /tmp/copy.sc
```

The size and the holes must move as you worked out beforehand. A hole that stays put was placed with a plain number.
