"""End-to-end orchestration pipeline for the 5-stage Mini-Lang compiler."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.errors import SemanticAnalysisError
from src.ir.generator import generate_tac
from src.ir.tac_instructions import TACInstruction
from src.lexer.scanner import tokenize_source, tokens_to_list
from src.lexer.tokens import Token
from src.parser.ast_nodes import Program
from src.parser.parser import parse_tokens
from src.runtime.interpreter import ExecutionResult, TACInterpreter
from src.semantics.analyzer import SemanticReport, analyze_program


@dataclass
class CompilationArtifacts:
    """Container holding the in-memory output of every Mini-Lang compilation stage."""

    source: str
    tokens: list[Token]
    ast: Program
    ast_dict: dict
    semantic_report: SemanticReport
    tac_instructions: list[TACInstruction]
    tac_text: str
    execution: ExecutionResult | None = None


class CompilerPipeline:
    """Orchestrates Lexing -> Parsing -> Semantics -> TAC Generation -> Execution."""

    def __init__(
        self,
        max_steps: int = TACInterpreter.DEFAULT_MAX_STEPS,
    ) -> None:
        self.max_steps = max_steps

    def compile_source(
        self,
        source: str,
        *,
        output_tac_path: str | Path | None = None,
        emit_stages_dir: str | Path | None = None,
        copy_source_to_stages: bool = False,
        run: bool = False,
        output_txt_path: str | Path | None = None,
    ) -> CompilationArtifacts:
        """Run the full compiler pipeline on `source` and optionally emit stage files."""
        stage_dir = Path(emit_stages_dir) if emit_stages_dir is not None else None
        if stage_dir is not None:
            stage_dir.mkdir(parents=True, exist_ok=True)
            if copy_source_to_stages:
                src_dest = stage_dir / "program.src"
                src_dest.write_text(source, encoding="utf-8")

        # Stage 1: Lexical Analysis
        tokens = tokenize_source(source)
        if stage_dir is not None:
            (stage_dir / "tokens.json").write_text(
                json.dumps(tokens_to_list(tokens), indent=2) + "\n",
                encoding="utf-8",
            )

        # Stage 2: Syntactic Analysis (snapshot raw syntactic AST before type annotation)
        ast = parse_tokens(tokens)
        raw_ast_dict = ast.to_dict(include_annotations=False)
        if stage_dir is not None:
            (stage_dir / "ast.json").write_text(
                json.dumps(raw_ast_dict, indent=2) + "\n",
                encoding="utf-8",
            )

        # Stage 3: Static Semantic Analysis
        semantic_report = analyze_program(ast, raise_on_error=False)
        if stage_dir is not None:
            (stage_dir / "semantic.json").write_text(
                json.dumps(semantic_report.to_dict(), indent=2) + "\n",
                encoding="utf-8",
            )
        if semantic_report.status != "PASSED":
            raise SemanticAnalysisError(
                issues=semantic_report.errors,
                report=semantic_report.to_dict(),
            )

        # Stage 4: Three-Address Code Generation
        tac_instructions, tac_text = generate_tac(ast)
        if output_tac_path is not None:
            out_path = Path(output_tac_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(tac_text, encoding="utf-8")
        if stage_dir is not None:
            (stage_dir / "program.tac").write_text(tac_text, encoding="utf-8")

        # Stage 5: Optional Execution in the TAC Runtime VM
        execution: ExecutionResult | None = None
        if run:
            interpreter = TACInterpreter(max_steps=self.max_steps)
            execution = interpreter.execute_text(tac_text)
            if output_txt_path is not None:
                txt_path = Path(output_txt_path)
                txt_path.parent.mkdir(parents=True, exist_ok=True)
                txt_path.write_text(execution.output_text, encoding="utf-8")
            if stage_dir is not None:
                (stage_dir / "output.txt").write_text(
                    execution.output_text,
                    encoding="utf-8",
                )

        return CompilationArtifacts(
            source=source,
            tokens=tokens,
            ast=ast,
            ast_dict=raw_ast_dict,
            semantic_report=semantic_report,
            tac_instructions=tac_instructions,
            tac_text=tac_text,
            execution=execution,
        )

    def compile_file(
        self,
        input_path: str | Path,
        *,
        output_tac_path: str | Path | None = None,
        emit_stages_dir: str | Path | None = None,
        copy_source_to_stages: bool = False,
        run: bool = False,
        output_txt_path: str | Path | None = None,
    ) -> CompilationArtifacts:
        """Read `input_path` and run `compile_source`."""
        src_path = Path(input_path)
        source = src_path.read_text(encoding="utf-8")
        should_copy = copy_source_to_stages
        if emit_stages_dir is not None:
            target_src = (Path(emit_stages_dir) / "program.src").resolve()
            if src_path.resolve() == target_src:
                should_copy = False
        return self.compile_source(
            source,
            output_tac_path=output_tac_path,
            emit_stages_dir=emit_stages_dir,
            copy_source_to_stages=should_copy,
            run=run,
            output_txt_path=output_txt_path,
        )
