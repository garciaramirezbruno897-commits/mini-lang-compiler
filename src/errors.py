"""Structured diagnostic and exception hierarchy for the Mini-Lang compiler."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SourceLocation:
    """1-based line and column coordinates within a Mini-Lang source file."""

    line: int
    column: int

    def to_dict(self) -> dict[str, int]:
        return {"line": self.line, "column": self.column}


class CompilerError(Exception):
    """Base exception for all Mini-Lang compilation and execution failures."""

    stage: str = "CompilerError"

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
        offending_text: str | None = None,
        hint: str | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.column = column
        self.offending_text = offending_text
        self.hint = hint
        super().__init__(self.format_diagnostic())

    def format_diagnostic(self) -> str:
        loc = ""
        if self.line is not None and self.column is not None:
            loc = f" at line {self.line}, column {self.column}"
        elif self.line is not None:
            loc = f" at line {self.line}"

        offending = (
            f" (found {self.offending_text!r})"
            if self.offending_text is not None
            else ""
        )
        base = f"[{self.stage}]{loc}: {self.message}{offending}"
        if self.hint:
            return f"{base}\n  Hint: {self.hint}"
        return base

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "stage": self.stage,
            "message": self.message,
        }
        if self.line is not None:
            data["line"] = self.line
        if self.column is not None:
            data["column"] = self.column
        if self.offending_text is not None:
            data["offending_text"] = self.offending_text
        if self.hint is not None:
            data["hint"] = self.hint
        return data


class LexicalError(CompilerError):
    """Raised when the lexical scanner encounters invalid tokens or unclosed comments."""

    stage = "LexicalError"


class MiniLangSyntaxError(CompilerError):
    """Raised when the LL(1) recursive-descent parser encounters invalid syntax."""

    stage = "SyntaxError"

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
        expected: str | None = None,
        actual: str | None = None,
        hint: str | None = None,
    ) -> None:
        self.expected = expected
        self.actual = actual
        super().__init__(
            message=message,
            line=line,
            column=column,
            offending_text=actual,
            hint=hint,
        )


@dataclass(frozen=True)
class SemanticIssue:
    """Single structured semantic error collected during AST validation."""

    category: str
    message: str
    line: int
    column: int
    hint: str

    def format_diagnostic(self) -> str:
        return (
            f"[SemanticError:{self.category}] at line {self.line}, column {self.column}: "
            f"{self.message}\n  Hint: {self.hint}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "hint": self.hint,
        }


class SemanticAnalysisError(CompilerError):
    """Raised when static semantic analysis detects one or more invariant violations."""

    stage = "SemanticError"

    def __init__(
        self,
        issues: list[SemanticIssue],
        report: dict[str, Any],
    ) -> None:
        self.issues = issues
        self.report = report
        first = issues[0] if issues else None
        summary_lines = [
            f"Semantic analysis failed with {len(issues)} error(s):"
        ] + [issue.format_diagnostic() for issue in issues]
        super().__init__(
            message="\n".join(summary_lines),
            line=first.line if first else None,
            column=first.column if first else None,
        )

    def format_diagnostic(self) -> str:
        return self.message


class CodeGenerationError(CompilerError):
    """Raised if an unexpected invariant fails during TAC generation."""

    stage = "CodeGenError"


class TACRuntimeError(CompilerError):
    """Raised during execution of Three-Address Code in the runtime interpreter."""

    stage = "RuntimeError"
