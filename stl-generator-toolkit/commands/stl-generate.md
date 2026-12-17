---
description: Design a custom 3D-printable woodworking jig or fixture, or re-export one edited in SolidCraft
argument-hint: <what the jig should do, or an edited .sc file>
---

Use the stl-generator skill for: $ARGUMENTS

- **An edited SolidCraft design (`.sc`), or a request to re-export one:** run
  `solidcraft_jig.py export` on it, as the skill's "With SolidCraft" section describes. Do not design
  a new jig or run `build`, which would discard the user's edits.
- **A jig that one of the ready scripts makes** (circle-cutting trammel, angle wedge, spacing blocks): use that script.
- **Anything else:** follow the skill's "Custom jigs" section. It picks SolidCraft or build123d, and
  has you verify the part by measuring it before handing it over.

The scripts are in `${CLAUDE_PLUGIN_ROOT}/skills/stl-generator/scripts/`.
