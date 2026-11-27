"""Runtime execution package for Mini-Lang Three-Address Code."""

from __future__ import annotations

from src.runtime.interpreter import (
    ExecutionResult,
    TACInterpreter,
    TACValue,
    run_tac_file,
    run_tac_text,
)

__all__ = [
    "ExecutionResult",
    "TACInterpreter",
    "TACValue",
    "run_tac_file",
    "run_tac_text",
]
