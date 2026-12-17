#!/usr/bin/env python3
"""
Build a jig as an editable SolidCraft design, and re-export it after an edit.

SolidCraft (https://solidcraft.io) is optional. With it installed, a custom jig comes
as a .sc design whose sizes are named parameters, next to the STL:

    python solidcraft_jig.py find                          # path and version; exit 1 if not installed
    python solidcraft_jig.py build jig.json -o my_jig      # my_jig.sc + my_jig.stl
    python solidcraft_jig.py inspect my_jig.sc             # parameters, size, holes
    python solidcraft_jig.py open my_jig.sc                # show it in SolidCraft
    python solidcraft_jig.py export my_jig.sc              # after an edit: a new my_jig.stl

The command file for `build` is described in references/solidcraft_jigs.md. The STL goes
through printcheck.py, so a jig that would misprint is refused and nothing is written.
"""

import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

MAC_CLI = "Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli"
DEFAULT_BED = "220x220x260"  # an Elegoo Neptune 4 Pro, as in printcheck.py
TIMEOUT = 300  # seconds; a jig builds in under one


class JigError(Exception):
    """A problem to show the user as one message, without a traceback."""


def find_cli():
    """Path of solidcraft-cli, or None. SOLIDCRAFT_CLI, when set, is the only place looked."""
    override = os.environ.get("SOLIDCRAFT_CLI")
    if override:
        return Path(override) if Path(override).is_file() else None
    on_path = shutil.which("solidcraft-cli")
    candidates = [
        on_path and Path(on_path),
        Path("/") / MAC_CLI,
        Path.home() / MAC_CLI,
        Path(r"C:\Program Files\SolidCraft\solidcraft-cli.exe"),
    ]
    return next((p for p in candidates if p and p.is_file()), None)


def require_cli():
    cli = find_cli()
    if cli is None:
        raise JigError("SolidCraft is not installed (no solidcraft-cli found)")
    return cli


def run_cli(*args):
    cli = require_cli()
    try:
        r = subprocess.run([cli, *map(str, args)], capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        raise JigError(f"SolidCraft did not finish within {TIMEOUT} s")
    if r.returncode != 0:
        raise JigError((r.stderr or r.stdout).strip().removeprefix("error: "))


def bed_size(text):
    from printcheck import parse_bed  # loads build123d, which `find` does without

    return parse_bed(text)


def add_bed(parser):
    parser.add_argument(
        "--bed", type=bed_size, default=DEFAULT_BED, metavar="XxYxZ",
        help="usable build volume in mm (default: %(default)s)",
    )


def base_name(output):
    """'guide 5.2mm', 'guide 5.2mm.sc' and 'guide 5.2mm.stl' all name the same jig."""
    name = str(output)
    for ending in (".sc", ".stl"):
        name = name.removesuffix(ending)
    return name


def checked_stl(step, tmp, stl, bed):
    """Print-check a STEP file into the folder tmp. Returns (the STL, the report that names `stl`).

    Exits if the part would misprint. The STL goes to its place only afterwards, with `place`,
    because export_stl does not say when it could not write a file.
    """
    from build123d import import_step

    from printcheck import export_checked

    made = Path(tmp) / "checked.stl"
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            export_checked(import_step(str(step)), str(made), bed)
    finally:
        sys.stderr.write(err.getvalue().replace(str(made), str(stl)))
    if not made.is_file():
        raise JigError(f"could not write an STL for {stl}")
    return made, out.getvalue().replace(str(made), str(stl))


def place(made, target):
    """Move a finished file to its place, or raise JigError and leave what was there."""
    if target.is_dir():
        raise JigError(f"{target} is a folder")
    try:
        shutil.move(made, target)
    except OSError as e:
        raise JigError(f"could not write {target}: {e.strerror}")


def back_up(design):
    """Rename a design to .bak, .bak2... so no earlier version is ever replaced."""
    n = 1
    while (backup := Path(f"{design}.bak{n if n > 1 else ''}")).exists():
        n += 1
    design.rename(backup)
    print(f"Earlier design kept as {backup}")


def stale(stl, design):
    if stl.exists():
        print(f"{stl} was not updated and does not match {design}", file=sys.stderr)


def build(spec, output, bed, force):
    name = base_name(output)
    design, stl = Path(name + ".sc"), Path(name + ".stl")
    if design.exists() and not force:
        raise JigError(f"{design} already exists and may hold edits; pass --force to replace it")
    require_folder(design)
    with tempfile.TemporaryDirectory() as tmp:
        new, step = Path(tmp) / "jig.sc", Path(tmp) / "jig.step"
        run_cli("run", spec, "--param-check", "strict", "--quiet", "--save", new, "--out", step)
        made, report = checked_stl(step, tmp, stl, bed)
        warnings = read_design(new)["warnings"]
        if design.exists():
            back_up(design)
        place(new, design)
        try:
            place(made, stl)
        except JigError:
            stale(stl, design)
            raise
    print(report, end="")
    print_warnings(warnings)
    print(f"Design saved to {design}: edit it in SolidCraft, save, then re-export")


def require_folder(path):
    if not path.parent.is_dir():
        raise JigError(f"the folder {path.parent} does not exist")


def require_design(path):
    if not path.is_file():
        raise JigError(f"{path} does not exist")
    if path.suffix != ".sc":
        raise JigError(f"{path} is not a SolidCraft design (.sc)")


def read_design(design):
    """Measure a saved design: {params, bodies, size, parts, holes, warnings}, lengths in mm."""
    require_design(design)
    steps = [
        {"command": "document.inspect", "params": {"sketches": False, "timeline": "summary"}},
        {"command": "inspect.measure", "params": {"summary": True}},
        {"command": "inspect.holes", "params": {}},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        script, out = Path(tmp) / "steps.json", Path(tmp) / "out.json"
        script.write_text(json.dumps(steps))
        run_cli("run", script, "--in", design, "--results", "--json-out", out, "--quiet")
        document, measured, holes = json.loads(out.read_text(encoding="utf-8"))
    boxes = [b["bbox"] for b in measured["bodies"]]
    if not boxes:
        raise JigError(f"{design} has no bodies, so there is nothing to print")

    def extent(boxes):
        return [max(b["max"][a] for b in boxes) - min(b["min"][a] for b in boxes) for a in range(3)]

    return {
        "params": [
            {k: p[k] for k in ("name", "expression", "comment")}
            for p in document["params"]
            if not p["model"]  # SolidCraft's own d1, d2... for sketch dimensions
        ],
        "bodies": len(boxes),
        "size": extent(boxes),
        "parts": [{"name": b["name"], "size": extent([b["bbox"]])} for b in measured["bodies"]],
        "holes": sorted(
            ({"center": h["center"], "diameter": h["diameter"]} for h in holes["holes"]),
            key=lambda h: h["center"][:2],
        ),
        "warnings": feature_warnings(document["timeline"]),
    }


def feature_warnings(timeline):
    """What SolidCraft knows is wrong but still exports: a cut that misses, a feature left out."""
    found = []
    for f in timeline:
        if f.get("suppressed"):
            found.append(f"{f['name']} is suppressed, so it is not in the jig")
        elif f.get("rolled_back"):
            found.append(f"{f['name']} is rolled back in the history, so it is not in the jig")
        elif f.get("warning"):
            found.append(f"{f['name']}: {f['warning']}")
    return found


def print_warnings(warnings):
    for w in warnings:
        print(f"  warning: {w}")


def count_holes(holes):
    """'6 holes (6 x 5.2 mm)'. A hole that breaks through an edge is not in SolidCraft's list."""
    sizes = Counter(round(h["diameter"], 2) for h in holes)
    detail = ", ".join(f"{n} x {d:g} mm" for d, n in sorted(sizes.items()))
    return f"{len(holes)} hole{'' if len(holes) == 1 else 's'}" + (f" ({detail})" if detail else "")


def print_params(design):
    for p in design["params"]:
        print(f"  {p['name']} = {p['expression']}" + (f"  ({p['comment']})" if p["comment"] else ""))


def inspect(path, as_json):
    design = read_design(path)
    if as_json:
        print(json.dumps(design, indent=1))
        return
    print_params(design)
    print("  size {:.2f} x {:.2f} x {:.2f} mm, {} body(ies)".format(*design["size"], design["bodies"]))
    if design["bodies"] > 1:
        for part in design["parts"]:
            print("    {}: {:.2f} x {:.2f} x {:.2f} mm".format(part["name"], *part["size"]))
    print(f"  {count_holes(design['holes'])}")
    for h in design["holes"]:
        print("    {:.2f} mm at {:.2f}, {:.2f}, {:.2f}".format(h["diameter"], *h["center"]))
    print_warnings(design["warnings"])


def export(path, output, bed):
    require_design(path)
    stl = Path(base_name(output or path) + ".stl")
    require_folder(stl)
    try:
        design = read_design(path)
        print(f"Exporting {path} as last saved:")
        print_params(design)
        print(f"  {count_holes(design['holes'])}")
        print_warnings(design["warnings"])
        with tempfile.TemporaryDirectory() as tmp:
            step = Path(tmp) / "jig.step"
            run_cli("run", "--in", path, "--out", step, "--quiet")
            made, report = checked_stl(step, tmp, stl, bed)
            place(made, stl)
        print(report, end="")
    except (JigError, SystemExit) as e:
        if isinstance(e, JigError):
            print(f"error: {e}", file=sys.stderr)
        stale(stl, path)
        sys.exit(1)


def open_design(design):
    require_design(design)
    if sys.platform == "win32":
        os.startfile(design)
    elif subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", design]).returncode != 0:
        raise JigError(f"could not open {design}")


def find():
    cli = require_cli()
    version = subprocess.run([cli, "--version"], capture_output=True, text=True).stdout.strip()
    print(f"{cli}\n{version}")  # one write, so `find | head -1` works


def main():
    sys.stdout.reconfigure(line_buffering=True)  # keep a refusal after the values it refers to
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("find", help="print SolidCraft's path and version; exit 1 if it is not installed")
    b = commands.add_parser("build", help="build a command file into NAME.sc and NAME.stl")
    b.add_argument("spec", type=Path, help="command file (JSON)")
    b.add_argument("-o", "--output", required=True, metavar="NAME", help="name for the .sc and .stl")
    add_bed(b)
    b.add_argument("--force", action="store_true", help="replace an existing design, keeping it as NAME.sc.bak, .bak2...")
    i = commands.add_parser("inspect", help="print a design's parameters, size and holes")
    i.add_argument("design", type=Path)
    i.add_argument("--json", action="store_true")
    o = commands.add_parser("open", help="show a design in SolidCraft")
    o.add_argument("design", type=Path)
    e = commands.add_parser("export", help="write the STL again from a saved design")
    e.add_argument("design", type=Path)
    e.add_argument("-o", "--output", type=Path, metavar="NAME", help="name for the .stl (default: the design's)")
    add_bed(e)
    args = parser.parse_args()
    try:
        if args.command == "find":
            find()
        elif args.command == "build":
            build(args.spec, args.output, args.bed, args.force)
        elif args.command == "inspect":
            inspect(args.design, args.json)
        elif args.command == "open":
            open_design(args.design)
        elif args.command == "export":
            export(args.design, args.output, args.bed)
    except (JigError, OSError) as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
