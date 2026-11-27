#!/usr/bin/env python3
"""Command-line interface to execute Three-Address Code (`.tac`) files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.errors import CompilerError
from src.runtime.interpreter import TACInterpreter


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run",
        description="Execute a Three-Address Code (.tac) file using the Mini-Lang TAC Interpreter.",
    )
    parser.add_argument(
        "tac_file",
        help="Path to the input .tac file.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Optional path to write captured program output (e.g. output.txt).",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=TACInterpreter.DEFAULT_MAX_STEPS,
        help=f"Maximum instruction execution steps before aborting (default: {TACInterpreter.DEFAULT_MAX_STEPS}).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    tac_path = Path(args.tac_file)
    if not tac_path.is_file():
        print(f"[IOError]: TAC file not found: '{tac_path}'", file=sys.stderr)
        return 2

    interpreter = TACInterpreter(max_steps=args.max_steps)
    try:
        result = interpreter.execute_file(tac_path)
    except CompilerError as exc:
        print(exc.format_diagnostic(), file=sys.stderr)
        return 1

    if result.output_text:
        sys.stdout.write(result.output_text)

    if args.output is not None:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(result.output_text, encoding="utf-8")

    return 0


if __name__ == "__main__":
    sys.exit(main())
