"""Structured Three-Address Code (TAC) instruction definitions."""

from __future__ import annotations

from dataclasses import dataclass


class TACInstruction:
    """Base class for all Three-Address Code instructions."""

    def render(self) -> str:
        raise NotImplementedError

    def __str__(self) -> str:
        return self.render()


@dataclass(frozen=True)
class CopyInstr(TACInstruction):
    """Copy / assignment instruction: `dest := src`."""

    dest: str
    src: str

    def render(self) -> str:
        return f"{self.dest} := {self.src}"


@dataclass(frozen=True)
class BinaryInstr(TACInstruction):
    """Binary operation instruction: `dest := left op right`."""

    dest: str
    left: str
    op: str
    right: str

    def render(self) -> str:
        return f"{self.dest} := {self.left} {self.op} {self.right}"


@dataclass(frozen=True)
class UnaryInstr(TACInstruction):
    """Unary operation instruction: `dest := !operand` or `dest := -operand`."""

    dest: str
    op: str
    operand: str

    def render(self) -> str:
        return f"{self.dest} := {self.op}{self.operand}"


@dataclass(frozen=True)
class LabelInstr(TACInstruction):
    """Control-flow label definition: `L1:`."""

    label: str

    def render(self) -> str:
        return f"{self.label}:"


@dataclass(frozen=True)
class GotoInstr(TACInstruction):
    """Unconditional jump instruction: `goto L1`."""

    label: str

    def render(self) -> str:
        return f"goto {self.label}"


@dataclass(frozen=True)
class CondJumpInstr(TACInstruction):
    """Conditional jump instruction: `if cond goto L1` or `ifFalse cond goto L1`."""

    condition: str
    label: str
    jump_if_true: bool = False

    def render(self) -> str:
        keyword = "if" if self.jump_if_true else "ifFalse"
        return f"{keyword} {self.condition} goto {self.label}"


@dataclass(frozen=True)
class RelCondJumpInstr(TACInstruction):
    """Relational conditional jump: `if left relop right goto L1`."""

    left: str
    op: str
    right: str
    label: str

    def render(self) -> str:
        return f"if {self.left} {self.op} {self.right} goto {self.label}"


@dataclass(frozen=True)
class PrintInstr(TACInstruction):
    """Output instruction: `print operand`."""

    operand: str

    def render(self) -> str:
        return f"print {self.operand}"


def format_tac(instructions: list[TACInstruction]) -> str:
    """Render a list of TACInstruction objects into a newline-terminated `.tac` text."""
    if not instructions:
        return ""
    return "\n".join(instr.render() for instr in instructions) + "\n"
