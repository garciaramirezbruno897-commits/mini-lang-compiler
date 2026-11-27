#!/usr/bin/env python3
"""Automated end-to-end and unit test runner for the Mini-Lang Compiler."""

from __future__ import annotations

import argparse
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.errors import CompilerError, SemanticAnalysisError
from src.pipeline import CompilerPipeline

POSITIVE_SUITES = ("basic", "control_flow", "integration")
NEGATIVE_SUITES = ("semantic_err",)


def run_positive_case(src_path: Path, update_goldens: bool = False) -> tuple[bool, str]:
    pipeline = CompilerPipeline()
    tac_path = src_path.with_suffix(".tac")
    out_path = src_path.with_suffix(".out")

    try:
        artifacts = pipeline.compile_file(src_path, run=True)
    except CompilerError as exc:
        return False, f"Unexpected compilation/runtime error:\n{exc.format_diagnostic()}"

    assert artifacts.execution is not None
    actual_tac = artifacts.tac_text
    actual_out = artifacts.execution.output_text

    if update_goldens:
        tac_path.write_text(actual_tac, encoding="utf-8")
        out_path.write_text(actual_out, encoding="utf-8")
        return True, f"Updated goldens ({len(artifacts.tac_instructions)} instrs)"

    if not tac_path.is_file():
        return False, f"Missing expected golden TAC file: {tac_path}"
    if not out_path.is_file():
        return False, f"Missing expected golden output file: {out_path}"

    expected_tac = tac_path.read_text(encoding="utf-8")
    expected_out = out_path.read_text(encoding="utf-8")

    if actual_tac != expected_tac:
        return (
            False,
            f"TAC mismatch in {src_path.name}:\n--- Expected ---\n{expected_tac}--- Actual ---\n{actual_tac}",
        )
    if actual_out != expected_out:
        return (
            False,
            f"Runtime output mismatch in {src_path.name}:\n--- Expected ---\n{expected_out!r}\n--- Actual ---\n{actual_out!r}",
        )

    return (
        True,
        f"OK ({len(artifacts.tokens)} tokens, {len(artifacts.tac_instructions)} TAC instrs, {artifacts.execution.steps_executed} VM steps)",
    )


def run_negative_case(src_path: Path) -> tuple[bool, str]:
    err_path = src_path.with_suffix(".err")
    if not err_path.is_file():
        return False, f"Missing expected error specification: {err_path}"

    spec = json.loads(err_path.read_text(encoding="utf-8"))
    expected_stage = spec["expected_stage"]
    expected_category = spec.get("expected_category")
    expected_line = spec.get("expected_line")
    expected_substring = spec.get("expected_substring", "")

    pipeline = CompilerPipeline()
    try:
        pipeline.compile_file(src_path, run=True)
    except CompilerError as exc:
        if exc.stage != expected_stage:
            return (
                False,
                f"Expected stage '{expected_stage}', got '{exc.stage}':\n{exc.format_diagnostic()}",
            )
        diag = exc.format_diagnostic()
        if expected_category is not None:
            if not isinstance(exc, SemanticAnalysisError):
                return False, f"Expected SemanticAnalysisError, got {type(exc).__name__}"
            categories = [i.category for i in exc.issues]
            if expected_category not in categories:
                return (
                    False,
                    f"Expected semantic category '{expected_category}', got {categories}",
                )
            if expected_line is not None:
                lines = [i.line for i in exc.issues]
                if expected_line not in lines:
                    return (
                        False,
                        f"Expected error on line {expected_line}, got lines {lines}",
                    )
        elif expected_line is not None and exc.line != expected_line:
            return (
                False,
                f"Expected error on line {expected_line}, got line {exc.line}:\n{diag}",
            )

        if expected_substring.lower() not in diag.lower():
            return (
                False,
                f"Expected substring {expected_substring!r} not found in diagnostic:\n{diag}",
            )
        return True, f"Rejected as expected ({expected_stage}" + (
            f":{expected_category}" if expected_category else ""
        ) + f" at line {expected_line})"

    return False, f"Negative test {src_path.name} unexpectedly succeeded without error!"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run all Mini-Lang test suites.")
    parser.add_argument(
        "--update-goldens",
        action="store_true",
        help="Generate or refresh expected .tac and .out files for positive tests.",
    )
    args = parser.parse_args(argv)

    tests_root = REPO_ROOT / "tests"
    total_programs = 0
    passed_programs = 0
    failures: list[str] = []

    print("=" * 72)
    print("Mini-Lang Compiler — End-to-End Program Test Suite")
    print("=" * 72)

    for suite in POSITIVE_SUITES:
        suite_dir = tests_root / suite
        src_files = sorted(suite_dir.glob("*.src"))
        print(f"\n[Suite: {suite}] ({len(src_files)} programs)")
        for src_file in src_files:
            total_programs += 1
            ok, msg = run_positive_case(src_file, update_goldens=args.update_goldens)
            status = "PASS" if ok else "FAIL"
            print(f"  [{status}] {src_file.name:<32} {msg}")
            if ok:
                passed_programs += 1
            else:
                failures.append(f"{suite}/{src_file.name}: {msg}")

    for suite in NEGATIVE_SUITES:
        suite_dir = tests_root / suite
        src_files = sorted(suite_dir.glob("*.src"))
        print(f"\n[Suite: {suite} (Negative Diagnostics)] ({len(src_files)} programs)")
        for src_file in src_files:
            total_programs += 1
            ok, msg = run_negative_case(src_file)
            status = "PASS" if ok else "FAIL"
            print(f"  [{status}] {src_file.name:<32} {msg}")
            if ok:
                passed_programs += 1
            else:
                failures.append(f"{suite}/{src_file.name}: {msg}")

    print("\n" + "=" * 72)
    print("Mini-Lang Compiler — Isolated Module Unit Tests")
    print("=" * 72)
    loader = unittest.TestLoader()
    unit_suite = loader.discover(start_dir=str(tests_root / "unit"), pattern="test_*.py")
    runner = unittest.TextTestRunner(stream=sys.stdout, verbosity=2)
    unit_result = runner.run(unit_suite)

    print("\n" + "=" * 72)
    print(
        f"SUMMARY: End-to-End Programs: {passed_programs}/{total_programs} passed | "
        f"Unit Tests: {unit_result.testsRun - len(unit_result.failures) - len(unit_result.errors)}/{unit_result.testsRun} passed"
    )
    print("=" * 72)

    if failures or not unit_result.wasSuccessful():
        for fail in failures:
            print(f"\n[FAILURE DETAIL] {fail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
