"""Command line entry point: inspect / edit / verify."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Dict, List

from . import profile as profile_mod
from . import verify as verify_mod
from .metrics import Measurer
from .package import Package
from .shapes import iter_shapes
from .textboxes import find_textbox, iter_textboxes, sync_branches


def _measurer(args) -> Measurer:
    return Measurer(getattr(args, "font", None))


def cmd_inspect(args) -> int:
    package = Package(args.template)
    data = profile_mod.build(package, _measurer(args))
    if args.out:
        profile_mod.dump(data, args.out)
        print(f"{args.out}: {len(data['boxes'])} text boxes")
    else:
        json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    return 0


def cmd_verify(args) -> int:
    package = Package(args.file)
    problems = verify_mod.run_all(package.document, _measurer(args))
    for problem in problems:
        print(problem)
    print(f"{args.file}: {len(problems)} problem(s)")
    return 1 if problems else 0


def _apply(package: Package, spec: Dict) -> List[str]:
    log: List[str] = []
    for entry in spec.get("boxes", []):
        box = find_textbox(package.document, entry["match"])
        if box is None:
            log.append(f"WARN  no text box matches {entry['match']!r}")
            continue
        for index, text in entry.get("set", {}).items():
            if box.set_text(int(index), text):
                log.append(f"set   {entry['match'][:10]}[{index}] -> {text[:20]}")
            else:
                log.append(f"WARN  paragraph {index} of {entry['match'][:10]!r} has no runs")
    for move in spec.get("moves", []):
        box = find_textbox(package.document, move["match"])
        if box is None:
            log.append(f"WARN  no text box matches move {move['match']!r}")
            continue
        target = (box.shape.y or 0) + move.get("dy", 0)
        box.shape.set_y(target)
        log.append(f"move  {move['match'][:10]} -> y={target:.1f}")
    for resize in spec.get("resize", []):
        box = find_textbox(package.document, resize["match"])
        if box is None:
            log.append(f"WARN  no text box matches resize {resize['match']!r}")
            continue
        box.shape.set_height(resize["height"])
        log.append(f"size  {resize['match'][:10]} -> h={resize['height']}")
    return log


def cmd_edit(args) -> int:
    with open(args.edits, encoding="utf-8") as handle:
        spec = json.load(handle)
    package = Package(args.file)
    before = Package(args.file).document
    for line in _apply(package, spec):
        print(line)
    synced = sync_branches(package.document)
    print(f"synced {synced} Choice/Fallback pairs")
    package.save(args.out)

    if args.check:
        after = Package(args.out)
        problems = verify_mod.run_all(after.document, _measurer(args))
        problems += verify_mod.check_style_collapse(before, after.document)
        for problem in problems:
            print(problem)
        if not after.parts_identical_to(package):
            print("[warn] package parts changed beyond document.xml")
        print(f"{args.out}: {len(problems)} problem(s)")
        return 1 if problems else 0
    return 0


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="resumeforge", description="Layout-safe resume text editing")
    parser.add_argument("--font", help="measured font file (defaults to a system CJK font)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="measure a template into a profile")
    p_inspect.add_argument("template")
    p_inspect.add_argument("-o", "--out")
    p_inspect.set_defaults(func=cmd_inspect)

    p_verify = sub.add_parser("verify", help="check invariants and layout fit")
    p_verify.add_argument("file")
    p_verify.set_defaults(func=cmd_verify)

    p_edit = sub.add_parser("edit", help="apply a text edit spec and keep the layout intact")
    p_edit.add_argument("file")
    p_edit.add_argument("--edits", required=True)
    p_edit.add_argument("-o", "--out", required=True)
    p_edit.add_argument("--check", action="store_true", help="verify the result before writing success")
    p_edit.set_defaults(func=cmd_edit)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
