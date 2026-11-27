"""Intermediate Representation (Three-Address Code) package for Mini-Lang."""

from __future__ import annotations

from src.ir.generator import TACGenerator, generate_tac
from src.ir.tac_instructions import (
    BinaryInstr,
    CondJumpInstr,
    CopyInstr,
    GotoInstr,
    LabelInstr,
    PrintInstr,
    RelCondJumpInstr,
    TACInstruction,
    UnaryInstr,
    format_tac,
)

__all__ = [
    "BinaryInstr",
    "CondJumpInstr",
    "CopyInstr",
    "GotoInstr",
    "LabelInstr",
    "PrintInstr",
    "RelCondJumpInstr",
    "TACGenerator",
    "TACInstruction",
    "UnaryInstr",
    "format_tac",
    "generate_tac",
]
