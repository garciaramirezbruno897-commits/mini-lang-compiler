#!/usr/bin/env python3
"""Command-line interface to compile Mini-Lang `.src` programs into `.tac` IR."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure repository root is importable regardless of current working directory.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.errors import CompilerError
from src.pipeline import CompilerPipeline
from src.runtime.interpreter import TACInterpreter


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compile",
        description="Compile a Mini-Lang source file (.src) to Three-Address Code (.tac).",
    )
    parser.add_argument(
        "input",
        help="Path to the input Mini-Lang source file (.src).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output path for the generated .tac file (defaults to <input_stem>.tac unless --emit-stages is used).",
    )
    parser.add_argument(
        "--emit-stages",
        dest="emit_stages",
        default=None,
        metavar="DIR",
        help="Directory to write stage artifacts (tokens.json, ast.json, semantic.json, program.tac, and output.txt with --run).",
    )
    parser.add_argument(
        "--copy-source",
        action="store_true",
        help="Also copy the input source file to <DIR>/program.src when --emit-stages is active.",
    )
    parser.add_argument(
        "--run",
        action="store_true",
        help="Execute the compiled TAC immediately in the Mini-Lang TAC VM.",
    )
    parser.add_argument(
        "--run-output",
        default=None,
        metavar="FILE",
        help="Optional file path to save execution output when --run is enabled.",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=TACInterpreter.DEFAULT_MAX_STEPS,
        help=f"Maximum VM execution steps when --run is enabled (default: {TACInterpreter.DEFAULT_MAX_STEPS}).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress status messages on stdout (still prints program output on --run).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"[IOError]: Input source file not found: '{input_path}'", file=sys.stderr)
        return 2

    output_tac = args.output
    if output_tac is None and args.emit_stages is None:
        output_tac = str(input_path.with_suffix(".tac"))

    pipeline = CompilerPipeline(max_steps=args.max_steps)

    try:
        artifacts = pipeline.compile_file(
            input_path,
            output_tac_path=output_tac,
            emit_stages_dir=args.emit_stages,
            copy_source_to_stages=args.copy_source,
            run=args.run,
            output_txt_path=args.run_output,
        )
    except CompilerError as exc:
        print(exc.format_diagnostic(), file=sys.stderr)
        return 1

    if not args.quiet:
        target_desc = output_tac or f"{args.emit_stages}/program.tac"
        print(
            f"Compiled '{input_path}' -> '{target_desc}' "
            f"({len(artifacts.tokens)} tokens, {len(artifacts.tac_instructions)} TAC instructions, "
            f"SEMANTIC ANALYSIS: {artifacts.semantic_report.status})"
        )

    if args.run and artifacts.execution is not None:
        if artifacts.execution.output_text:
            sys.stdout.write(artifacts.execution.output_text)

    return 0


if __name__ == "__main__":
    sys.exit(main())
