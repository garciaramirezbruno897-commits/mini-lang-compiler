"""Deterministic Three-Address Code (TAC) generator for validated Mini-Lang ASTs."""

from __future__ import annotations

from src.errors import CodeGenerationError
from src.ir.tac_instructions import (
    BinaryInstr,
    CondJumpInstr,
    CopyInstr,
    GotoInstr,
    LabelInstr,
    PrintInstr,
    TACInstruction,
    UnaryInstr,
    format_tac,
)
from src.parser.ast_nodes import (
    Assignment,
    BinaryExpression,
    Block,
    BooleanLiteral,
    Expression,
    Identifier,
    IfStatement,
    IntegerLiteral,
    PrintStatement,
    Program,
    Statement,
    UnaryExpression,
    VariableDeclaration,
    WhileStatement,
)


class TACGenerator:
    """Lowers a semantically validated Mini-Lang AST into sequential Three-Address Code."""

    def __init__(self) -> None:
        self._temp_counter = 0
        self._label_counter = 0
        self.instructions: list[TACInstruction] = []

    def generate(self, program: Program) -> list[TACInstruction]:
        """Translate `program` into an ordered list of TACInstruction objects."""
        self._temp_counter = 0
        self._label_counter = 0
        self.instructions = []

        for stmt in program.statements:
            self._emit_statement(stmt)

        return list(self.instructions)

    def _new_temp(self) -> str:
        self._temp_counter += 1
        return f"t{self._temp_counter}"

    def _new_label(self) -> str:
        self._label_counter += 1
        return f"L{self._label_counter}"

    def _emit(self, instr: TACInstruction) -> None:
        self.instructions.append(instr)

    # ------------------------------------------------------------------
    # Statement lowering
    # ------------------------------------------------------------------

    def _emit_statement(self, stmt: Statement) -> None:
        if isinstance(stmt, VariableDeclaration):
            if stmt.initializer is not None:
                dest = stmt.storage_name or stmt.name
                val = self._emit_expression(stmt.initializer)
                self._emit(CopyInstr(dest=dest, src=val))
            return

        if isinstance(stmt, Assignment):
            dest = stmt.storage_name or stmt.target
            val = self._emit_expression(stmt.value)
            self._emit(CopyInstr(dest=dest, src=val))
            return

        if isinstance(stmt, Block):
            for inner in stmt.statements:
                self._emit_statement(inner)
            return

        if isinstance(stmt, PrintStatement):
            val = self._emit_expression(stmt.expression)
            self._emit(PrintInstr(operand=val))
            return

        if isinstance(stmt, IfStatement):
            self._emit_if(stmt)
            return

        if isinstance(stmt, WhileStatement):
            self._emit_while(stmt)
            return

        raise CodeGenerationError(
            message=f"Unsupported AST statement during TAC generation: {type(stmt).__name__}",
            line=stmt.line,
            column=stmt.column,
        )

    def _emit_if(self, stmt: IfStatement) -> None:
        cond_operand = self._emit_expression(stmt.condition)
        if stmt.else_block is None:
            end_label = self._new_label()
            self._emit(
                CondJumpInstr(
                    condition=cond_operand,
                    label=end_label,
                    jump_if_true=False,
                )
            )
            self._emit_statement(stmt.then_block)
            self._emit(LabelInstr(label=end_label))
        else:
            else_label = self._new_label()
            end_label = self._new_label()
            self._emit(
                CondJumpInstr(
                    condition=cond_operand,
                    label=else_label,
                    jump_if_true=False,
                )
            )
            self._emit_statement(stmt.then_block)
            self._emit(GotoInstr(label=end_label))
            self._emit(LabelInstr(label=else_label))
            self._emit_statement(stmt.else_block)
            self._emit(LabelInstr(label=end_label))

    def _emit_while(self, stmt: WhileStatement) -> None:
        start_label = self._new_label()
        exit_label = self._new_label()
        self._emit(LabelInstr(label=start_label))
        cond_operand = self._emit_expression(stmt.condition)
        self._emit(
            CondJumpInstr(
                condition=cond_operand,
                label=exit_label,
                jump_if_true=False,
            )
        )
        self._emit_statement(stmt.body)
        self._emit(GotoInstr(label=start_label))
        self._emit(LabelInstr(label=exit_label))

    # ------------------------------------------------------------------
    # Expression lowering
    # ------------------------------------------------------------------

    def _emit_expression(self, expr: Expression) -> str:
        if isinstance(expr, IntegerLiteral):
            return str(expr.value)

        if isinstance(expr, BooleanLiteral):
            return "true" if expr.value else "false"

        if isinstance(expr, Identifier):
            return expr.storage_name or expr.name

        if isinstance(expr, UnaryExpression):
            operand = self._emit_expression(expr.operand)
            temp = self._new_temp()
            self._emit(UnaryInstr(dest=temp, op=expr.operator, operand=operand))
            return temp

        if isinstance(expr, BinaryExpression):
            left = self._emit_expression(expr.left)
            right = self._emit_expression(expr.right)
            temp = self._new_temp()
            self._emit(
                BinaryInstr(dest=temp, left=left, op=expr.operator, right=right)
            )
            return temp

        raise CodeGenerationError(
            message=f"Unsupported AST expression during TAC generation: {type(expr).__name__}",
            line=expr.line,
            column=expr.column,
        )


def generate_tac(program: Program) -> tuple[list[TACInstruction], str]:
    """Generate both structured TACInstruction objects and rendered `.tac` text."""
    gen = TACGenerator()
    instructions = gen.generate(program)
    return instructions, format_tac(instructions)
