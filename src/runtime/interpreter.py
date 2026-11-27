"""Three-Address Code (TAC) Interpreter and Virtual Machine."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Union

from src.errors import TACRuntimeError

TACValue = Union[int, bool]

_LABEL_PREFIX_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_$]*)\s*:\s*(.*)$")
_GOTO_RE = re.compile(r"^goto\s+([A-Za-z_][A-Za-z0-9_$]*)$")
_IF_FALSE_RE = re.compile(r"^ifFalse\s+(\S+)\s+goto\s+([A-Za-z_][A-Za-z0-9_$]*)$")
_IF_SIMPLE_RE = re.compile(r"^if\s+(\S+)\s+goto\s+([A-Za-z_][A-Za-z0-9_$]*)$")
_IF_REL_RE = re.compile(
    r"^if\s+(\S+)\s*(<=|>=|==|!=|<|>|&&|\|\|)\s*(\S+)\s+goto\s+([A-Za-z_][A-Za-z0-9_$]*)$"
)
_PRINT_RE = re.compile(r"^print\s+(\S+)$")
_ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_$]*)\s*:=\s*(.+)$")
_UNARY_RE = re.compile(r"^(!|-)\s*(\S+)$")
_BINARY_RE = re.compile(r"^(\S+)\s+(\+|-|\*|/|<=|>=|==|!=|<|>|&&|\|\|)\s+(\S+)$")
_INT_RE = re.compile(r"^-?[0-9]+$")


@dataclass(frozen=True)
class _ParsedOp:
    kind: str
    line_no: int
    raw: str
    args: tuple[str, ...]


@dataclass
class ExecutionResult:
    """Result of executing a `.tac` program in the TAC Virtual Machine."""

    output_lines: list[str]
    environment: dict[str, TACValue]
    steps_executed: int

    @property
    def output_text(self) -> str:
        if not self.output_lines:
            return ""
        return "\n".join(self.output_lines) + "\n"


class TACInterpreter:
    """Parses and executes `.tac` Three-Address Code instruction streams deterministically."""

    DEFAULT_MAX_STEPS = 100_000

    def __init__(self, max_steps: int = DEFAULT_MAX_STEPS) -> None:
        if max_steps <= 0:
            raise ValueError("max_steps must be positive")
        self.max_steps = max_steps

    def execute_text(self, tac_text: str) -> ExecutionResult:
        """Parse and execute `tac_text`, returning captured output and final VM memory."""
        ops, labels = self._parse_program(tac_text)
        env: dict[str, TACValue] = {}
        output_lines: list[str] = []
        pc = 0
        steps = 0
        num_ops = len(ops)

        while pc < num_ops:
            if steps >= self.max_steps:
                op = ops[pc]
                raise TACRuntimeError(
                    message=f"Execution exceeded maximum step limit ({self.max_steps}); possible infinite loop",
                    line=op.line_no,
                    offending_text=op.raw,
                    hint="Verify loop termination conditions or increase --max-steps if the computation is intentionally long.",
                )

            op = ops[pc]
            steps += 1

            if op.kind == "COPY":
                dest, src = op.args
                env[dest] = self._eval_operand(src, env, op.line_no)
                pc += 1

            elif op.kind == "UNARY":
                dest, operator, operand_str = op.args
                val = self._eval_operand(operand_str, env, op.line_no)
                env[dest] = self._apply_unary(operator, val, op.line_no, op.raw)
                pc += 1

            elif op.kind == "BINARY":
                dest, left_str, operator, right_str = op.args
                left_val = self._eval_operand(left_str, env, op.line_no)
                right_val = self._eval_operand(right_str, env, op.line_no)
                env[dest] = self._apply_binary(
                    operator, left_val, right_val, op.line_no, op.raw
                )
                pc += 1

            elif op.kind == "GOTO":
                (target_label,) = op.args
                pc = self._resolve_label(target_label, labels, op.line_no)

            elif op.kind == "IF_TRUE":
                cond_str, target_label = op.args
                cond_val = self._eval_operand(cond_str, env, op.line_no)
                if not isinstance(cond_val, bool):
                    raise TACRuntimeError(
                        message=f"Conditional jump requires boolean operand, got {cond_val!r}",
                        line=op.line_no,
                        offending_text=op.raw,
                        hint="Ensure conditional jump operands evaluate to 'true' or 'false'.",
                    )
                if cond_val:
                    pc = self._resolve_label(target_label, labels, op.line_no)
                else:
                    pc += 1

            elif op.kind == "IF_FALSE":
                cond_str, target_label = op.args
                cond_val = self._eval_operand(cond_str, env, op.line_no)
                if not isinstance(cond_val, bool):
                    raise TACRuntimeError(
                        message=f"Conditional jump requires boolean operand, got {cond_val!r}",
                        line=op.line_no,
                        offending_text=op.raw,
                        hint="Ensure conditional jump operands evaluate to 'true' or 'false'.",
                    )
                if not cond_val:
                    pc = self._resolve_label(target_label, labels, op.line_no)
                else:
                    pc += 1

            elif op.kind == "IF_REL":
                left_str, operator, right_str, target_label = op.args
                left_val = self._eval_operand(left_str, env, op.line_no)
                right_val = self._eval_operand(right_str, env, op.line_no)
                cond_val = self._apply_binary(
                    operator, left_val, right_val, op.line_no, op.raw
                )
                if not isinstance(cond_val, bool):
                    raise TACRuntimeError(
                        message="Relational jump condition did not evaluate to boolean",
                        line=op.line_no,
                        offending_text=op.raw,
                    )
                if cond_val:
                    pc = self._resolve_label(target_label, labels, op.line_no)
                else:
                    pc += 1

            elif op.kind == "PRINT":
                (operand_str,) = op.args
                val = self._eval_operand(operand_str, env, op.line_no)
                output_lines.append(_format_value(val))
                pc += 1

            else:
                raise TACRuntimeError(
                    message=f"Internal VM error: unknown opcode {op.kind!r}",
                    line=op.line_no,
                )

        return ExecutionResult(
            output_lines=output_lines,
            environment=env,
            steps_executed=steps,
        )

    def execute_file(self, path: str | Path) -> ExecutionResult:
        """Load and execute a `.tac` file from disk."""
        tac_text = Path(path).read_text(encoding="utf-8")
        return self.execute_text(tac_text)

    # ------------------------------------------------------------------
    # TAC Parser
    # ------------------------------------------------------------------

    def _parse_program(
        self, tac_text: str
    ) -> tuple[list[_ParsedOp], dict[str, int]]:
        ops: list[_ParsedOp] = []
        labels: dict[str, int] = {}

        for line_no, raw_line in enumerate(tac_text.splitlines(), start=1):
            cleaned = _strip_tac_comment(raw_line).strip()
            if not cleaned:
                continue

            # Allow one or more label prefixes on a line (e.g. `L1:` or `L1: z := 1`),
            # while avoiding misclassifying `:=` as a label colon.
            while True:
                if ":=" in cleaned.split()[0] if cleaned else False:
                    break
                label_match = _LABEL_PREFIX_RE.match(cleaned)
                if label_match and not cleaned.startswith(":="):
                    # Verify the matched colon is not part of `:=`
                    colon_pos = cleaned.find(":")
                    if colon_pos + 1 < len(cleaned) and cleaned[colon_pos + 1] == "=":
                        break
                    label_name = label_match.group(1)
                    if label_name in labels:
                        raise TACRuntimeError(
                            message=f"Duplicate TAC label definition '{label_name}'",
                            line=line_no,
                            offending_text=raw_line.strip(),
                            hint="Each label in a .tac file must have a unique identifier.",
                        )
                    labels[label_name] = len(ops)
                    cleaned = label_match.group(2).strip()
                    if not cleaned:
                        break
                else:
                    break

            if not cleaned:
                continue

            ops.append(self._parse_instruction(cleaned, line_no))

        return ops, labels

    def _parse_instruction(self, text: str, line_no: int) -> _ParsedOp:
        m = _GOTO_RE.match(text)
        if m:
            return _ParsedOp("GOTO", line_no, text, (m.group(1),))

        m = _IF_FALSE_RE.match(text)
        if m:
            return _ParsedOp("IF_FALSE", line_no, text, (m.group(1), m.group(2)))

        m = _IF_REL_RE.match(text)
        if m:
            return _ParsedOp(
                "IF_REL",
                line_no,
                text,
                (m.group(1), m.group(2), m.group(3), m.group(4)),
            )

        m = _IF_SIMPLE_RE.match(text)
        if m:
            return _ParsedOp("IF_TRUE", line_no, text, (m.group(1), m.group(2)))

        m = _PRINT_RE.match(text)
        if m:
            return _ParsedOp("PRINT", line_no, text, (m.group(1),))

        m = _ASSIGN_RE.match(text)
        if m:
            dest = m.group(1)
            rhs = m.group(2).strip()

            # Check binary operation first (`a + b`, `x <= 3`, `a && b`, `-5 + 3`)
            bin_m = _BINARY_RE.match(rhs)
            if bin_m:
                return _ParsedOp(
                    "BINARY",
                    line_no,
                    text,
                    (dest, bin_m.group(1), bin_m.group(2), bin_m.group(3)),
                )

            # Negative integer literal copy (`x := -5`) vs general unary op (`t1 := -x`, `t1 := !ok`)
            if _INT_RE.match(rhs) or rhs in ("true", "false"):
                return _ParsedOp("COPY", line_no, text, (dest, rhs))

            un_m = _UNARY_RE.match(rhs)
            if un_m:
                return _ParsedOp(
                    "UNARY",
                    line_no,
                    text,
                    (dest, un_m.group(1), un_m.group(2)),
                )

            # Simple variable/temporary copy (`x := t1`)
            if " " not in rhs:
                return _ParsedOp("COPY", line_no, text, (dest, rhs))

        raise TACRuntimeError(
            message="Malformed Three-Address Code instruction",
            line=line_no,
            offending_text=text,
            hint="Valid TAC instructions: 'x := y', 't1 := a op b', 't1 := !x', 'L1:', 'goto L1', 'if cond goto L1', 'ifFalse cond goto L1', 'print x'.",
        )

    # ------------------------------------------------------------------
    # Operand & operator evaluation
    # ------------------------------------------------------------------

    def _eval_operand(
        self, token: str, env: dict[str, TACValue], line_no: int
    ) -> TACValue:
        if token == "true":
            return True
        if token == "false":
            return False
        if _INT_RE.match(token):
            return int(token)
        if token in env:
            return env[token]
        raise TACRuntimeError(
            message=f"Read of uninitialized or undefined variable/temporary '{token}'",
            line=line_no,
            offending_text=token,
            hint=f"Assign a value to '{token}' before reading or printing it.",
        )

    def _resolve_label(
        self, label: str, labels: dict[str, int], line_no: int
    ) -> int:
        if label not in labels:
            raise TACRuntimeError(
                message=f"Jump target label '{label}' is not defined in TAC program",
                line=line_no,
                offending_text=label,
                hint=f"Define '{label}:' in the TAC program before jumping to it.",
            )
        return labels[label]

    def _apply_unary(
        self, op: str, val: TACValue, line_no: int, raw: str
    ) -> TACValue:
        if op == "!":
            if not isinstance(val, bool):
                raise TACRuntimeError(
                    message=f"Unary '!' expects boolean operand at runtime, got {val!r}",
                    line=line_no,
                    offending_text=raw,
                )
            return not val
        if op == "-":
            if isinstance(val, bool) or not isinstance(val, int):
                raise TACRuntimeError(
                    message=f"Unary '-' expects integer operand at runtime, got {val!r}",
                    line=line_no,
                    offending_text=raw,
                )
            return -val
        raise TACRuntimeError(
            message=f"Unsupported unary operator '{op}'",
            line=line_no,
            offending_text=raw,
        )

    def _apply_binary(
        self,
        op: str,
        left: TACValue,
        right: TACValue,
        line_no: int,
        raw: str,
    ) -> TACValue:
        if op in ("+", "-", "*", "/", "<", "<=", ">", ">="):
            if (
                isinstance(left, bool)
                or isinstance(right, bool)
                or not isinstance(left, int)
                or not isinstance(right, int)
            ):
                raise TACRuntimeError(
                    message=f"Operator '{op}' expects integer operands at runtime",
                    line=line_no,
                    offending_text=raw,
                )
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                if right == 0:
                    raise TACRuntimeError(
                        message="Integer division by zero during TAC execution",
                        line=line_no,
                        offending_text=raw,
                        hint="Ensure the divisor is non-zero before performing '/'.",
                    )
                # Truncate toward zero (standard C/Java integer division semantics)
                return int(left / right)
            if op == "<":
                return left < right
            if op == "<=":
                return left <= right
            if op == ">":
                return left > right
            if op == ">=":
                return left >= right

        if op in ("&&", "||"):
            if not isinstance(left, bool) or not isinstance(right, bool):
                raise TACRuntimeError(
                    message=f"Logical operator '{op}' expects boolean operands at runtime",
                    line=line_no,
                    offending_text=raw,
                )
            return (left and right) if op == "&&" else (left or right)

        if op in ("==", "!="):
            if type(left) is not type(right):
                raise TACRuntimeError(
                    message=f"Equality operator '{op}' requires matching runtime types",
                    line=line_no,
                    offending_text=raw,
                )
            return (left == right) if op == "==" else (left != right)

        raise TACRuntimeError(
            message=f"Unsupported binary operator '{op}'",
            line=line_no,
            offending_text=raw,
        )


def _strip_tac_comment(line: str) -> str:
    """Strip `# ...` or `// ...` comments from a TAC line."""
    for marker in ("//", "#"):
        idx = line.find(marker)
        if idx != -1:
            line = line[:idx]
    return line


def _format_value(val: TACValue) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    return str(val)


def run_tac_text(
    tac_text: str, max_steps: int = TACInterpreter.DEFAULT_MAX_STEPS
) -> ExecutionResult:
    """Convenience wrapper executing a TAC string."""
    return TACInterpreter(max_steps=max_steps).execute_text(tac_text)


def run_tac_file(
    path: str | Path, max_steps: int = TACInterpreter.DEFAULT_MAX_STEPS
) -> ExecutionResult:
    """Convenience wrapper executing a `.tac` file."""
    return TACInterpreter(max_steps=max_steps).execute_file(path)
