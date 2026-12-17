#!/usr/bin/env python3
"""
Build a jig as an editable SolidCraft design, and re-export it after an edit.

SolidCraft (https://solidcraft.io) is optional. With it installed, a custom jig comes
as a .sc design whose sizes are named parameters, next to the STL:

    python solidcraft_jig.py find                          # path and version; exit 1 if not installed
    python solidcraft_jig.py build jig.json -o my_jig      # my_jig.sc + my_jig.stl
    python solidcraft_jig.py inspect my_jig.sc             # parameters, size, holes
    python solidcraft_jig.py export my_jig.sc              # after an edit: a new my_jig.stl

The command file for `build` is described in references/solidcraft_jigs.md. The STL goes
through printcheck.py, so a jig that would misprint is refused and nothing is written.
"""

import argparse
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


def write_stl(step, stl, bed):
    """Print-check a STEP file and write the STL. Exits without writing if it would misprint."""
    from build123d import import_step

    from printcheck import export_checked

    export_checked(import_step(str(step)), str(stl), bed)


def build(spec, name, bed, force, open_after):
    name = str(name)
    for ending in (".sc", ".stl"):
        name = name.removesuffix(ending)
    design, stl = Path(name + ".sc"), Path(name + ".stl")
    if design.exists() and not force:
        raise JigError(f"{design} already exists and may hold edits; pass --force to replace it")
    require_folder(design)
    with tempfile.TemporaryDirectory() as tmp:
        new, step = Path(tmp) / "jig.sc", Path(tmp) / "jig.step"
        run_cli("run", spec, "--param-check", "strict", "--quiet", "--save", new, "--out", step)
        write_stl(step, stl, bed)
        if design.exists():
            design.replace(str(design) + ".bak")
        shutil.move(new, design)
    print(f"Design saved to {design}: edit it in SolidCraft, save, then re-export")
    if open_after:
        open_design(design)


def require_folder(path):
    if not path.parent.is_dir():
        raise JigError(f"the folder {path.parent} does not exist")


def require_design(path):
    if not path.is_file():
        raise JigError(f"{path} does not exist")
    if path.suffix != ".sc":
        raise JigError(f"{path} is not a SolidCraft design (.sc)")


def read_design(design):
    """Measure a saved design: {params, bodies, size, parts, holes}, lengths in mm."""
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
    }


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


def export(path, output, bed):
    require_design(path)
    stl = output or path.with_suffix(".stl")
    require_folder(stl)
    try:
        design = read_design(path)
        print(f"Exporting {path} as last saved:")
        print_params(design)
        print(f"  {count_holes(design['holes'])}")
        with tempfile.TemporaryDirectory() as tmp:
            step = Path(tmp) / "jig.step"
            run_cli("run", "--in", path, "--out", step, "--quiet")
            write_stl(step, stl, bed)
    except (JigError, SystemExit) as e:
        if isinstance(e, JigError):
            print(f"error: {e}", file=sys.stderr)
        if stl.exists():
            print(f"{stl} was not updated and does not match {path}", file=sys.stderr)
        sys.exit(1)


def open_design(design):
    """Show the design in SolidCraft. The jig is already written, so a failure only warns."""
    try:
        if sys.platform == "win32":
            os.startfile(design)
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", design], check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"  warning: could not open {design}: {e}")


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
    b.add_argument("--force", action="store_true", help="replace an existing design, keeping it as NAME.sc.bak")
    b.add_argument("--open", action="store_true", help="open the design in SolidCraft")
    i = commands.add_parser("inspect", help="print a design's parameters, size and holes")
    i.add_argument("design", type=Path)
    i.add_argument("--json", action="store_true")
    e = commands.add_parser("export", help="write the STL again from a saved design")
    e.add_argument("design", type=Path)
    e.add_argument("-o", "--output", type=Path, metavar="STL", help="default: the design's name with .stl")
    add_bed(e)
    args = parser.parse_args()
    try:
        if args.command == "find":
            find()
        elif args.command == "build":
            build(args.spec, args.output, args.bed, args.force, args.open)
        elif args.command == "inspect":
            inspect(args.design, args.json)
        elif args.command == "export":
            export(args.design, args.output, args.bed)
    except JigError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
