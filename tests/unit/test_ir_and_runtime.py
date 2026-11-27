"""Unit tests for Stage 4 (TAC IR), Stage 5 (Runtime VM), and Pipeline/CLI."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import compile as compile_cli
from scripts import run as run_cli
from src.errors import TACRuntimeError
from src.pipeline import CompilerPipeline
from src.runtime import TACInterpreter, run_tac_text


class TestIRAndRuntime(unittest.TestCase):
    def test_handout_assignment_and_inline_conditional_tac(self) -> None:
        # Exact TAC style shown in Computer_Theory_final_project(1).pdf Page 2
        tac = """
        x := 3
        y := 7
        if x < y goto L1
        z := 0
        goto L2
        L1: z := 1
        L2:
        print z
        """
        res = run_tac_text(tac)
        self.assertEqual(res.output_text, "1\n")

    def test_proyecto_2026_end_to_end_pipeline(self) -> None:
        src = """
        int x;
        int sum;
        bool ok;
        x = 1;
        sum = 0;
        while (x <= 3) {
            sum = sum + x;
            x = x + 1;
        }
        ok = sum == 6;
        if (ok) {
            print(sum);
        } else {
            print(0);
        }
        """
        artifacts = CompilerPipeline().compile_source(src, run=True)
        self.assertEqual(artifacts.semantic_report.status, "PASSED")
        assert artifacts.execution is not None
        self.assertEqual(artifacts.execution.output_text, "6\n")
        self.assertIn("t1 := x <= 3", artifacts.tac_text)
        self.assertIn("ifFalse t1 goto L2", artifacts.tac_text)

    def test_division_by_zero_raises_runtime_error(self) -> None:
        src = """
        int a = 10;
        int b = 0;
        print(a / b);
        """
        artifacts = CompilerPipeline().compile_source(src, run=False)
        with self.assertRaises(TACRuntimeError) as ctx:
            run_tac_text(artifacts.tac_text)
        self.assertIn("division by zero", ctx.exception.message.lower())

    def test_negative_integer_division_truncates_toward_zero(self) -> None:
        src = """
        int q = -7 / 2;
        print(q);
        """
        artifacts = CompilerPipeline().compile_source(src, run=True)
        assert artifacts.execution is not None
        self.assertEqual(artifacts.execution.output_text, "-3\n")

    def test_infinite_loop_max_steps_safeguard(self) -> None:
        src = """
        while (true) {
            print(1);
        }
        """
        artifacts = CompilerPipeline().compile_source(src, run=False)
        vm = TACInterpreter(max_steps=25)
        with self.assertRaises(TACRuntimeError) as ctx:
            vm.execute_text(artifacts.tac_text)
        self.assertIn("maximum step limit", ctx.exception.message)

    def test_cli_compile_and_run_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            src_file = tmp_dir / "sample.src"
            tac_file = tmp_dir / "sample.tac"
            out_file = tmp_dir / "sample.out"
            stages_dir = tmp_dir / "stages"

            src_file.write_text("int a = 4;\nint b = 5;\nprint(a * b);\n", encoding="utf-8")

            rc_compile = compile_cli.main(
                [
                    str(src_file),
                    "-o",
                    str(tac_file),
                    "--emit-stages",
                    str(stages_dir),
                    "--quiet",
                ]
            )
            self.assertEqual(rc_compile, 0)
            self.assertTrue((stages_dir / "tokens.json").is_file())
            self.assertTrue((stages_dir / "ast.json").is_file())
            self.assertTrue((stages_dir / "semantic.json").is_file())
            self.assertTrue((stages_dir / "program.tac").is_file())

            rc_run = run_cli.main([str(tac_file), "-o", str(out_file)])
            self.assertEqual(rc_run, 0)
            self.assertEqual(out_file.read_text(encoding="utf-8"), "20\n")


if __name__ == "__main__":
    unittest.main()
