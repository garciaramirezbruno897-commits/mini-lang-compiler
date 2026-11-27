"""Static Semantic Analyzer enforcing scope rules and strict typing on Mini-Lang ASTs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.errors import SemanticAnalysisError, SemanticIssue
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
from src.semantics.symbol_table import SymbolTableManager

_ERROR_TYPE = "<error>"


@dataclass
class SemanticReport:
    """Complete result of static semantic validation, serializable to `semantic.json`."""

    status: str
    summary: dict[str, int]
    symbol_table: list[dict[str, Any]]
    annotated_ast: dict[str, Any]
    errors: list[SemanticIssue]

    def format_summary(self) -> str:
        return (
            f"SEMANTIC ANALYSIS: {self.status}\n"
            f"Undeclared variables: {self.summary['undeclared_variables']}\n"
            f"Duplicate declarations: {self.summary['duplicate_declarations']}\n"
            f"Type errors: {self.summary['type_errors']}\n"
            f"Invalid conditions: {self.summary['invalid_conditions']}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "summary": dict(self.summary),
            "symbol_table": list(self.symbol_table),
            "annotated_ast": self.annotated_ast,
            "errors": [err.to_dict() for err in self.errors],
        }


class SemanticAnalyzer:
    """Walks a Mini-Lang Program AST, populates symbol tables, and verifies type rules."""

    def __init__(self) -> None:
        self.symbols = SymbolTableManager()
        self.issues: list[SemanticIssue] = []
        self.summary: dict[str, int] = {
            "undeclared_variables": 0,
            "duplicate_declarations": 0,
            "type_errors": 0,
            "invalid_conditions": 0,
        }

    def analyze(self, program: Program, raise_on_error: bool = True) -> SemanticReport:
        """Validate `program`, annotate AST nodes in place, and return a SemanticReport."""
        for stmt in program.statements:
            self._check_statement(stmt)

        status = "PASSED" if not self.issues else "FAILED"
        report = SemanticReport(
            status=status,
            summary=dict(self.summary),
            symbol_table=self.symbols.to_list(),
            annotated_ast=program.to_dict(include_annotations=True),
            errors=list(self.issues),
        )
        if raise_on_error and self.issues:
            raise SemanticAnalysisError(issues=self.issues, report=report.to_dict())
        return report

    # ------------------------------------------------------------------
    # Statement checking
    # ------------------------------------------------------------------

    def _check_statement(self, stmt: Statement) -> None:
        if isinstance(stmt, VariableDeclaration):
            self._check_declaration(stmt)
        elif isinstance(stmt, Assignment):
            self._check_assignment(stmt)
        elif isinstance(stmt, Block):
            self._check_block(stmt)
        elif isinstance(stmt, IfStatement):
            self._check_if(stmt)
        elif isinstance(stmt, WhileStatement):
            self._check_while(stmt)
        elif isinstance(stmt, PrintStatement):
            self._check_print(stmt)
        else:
            raise TypeError(f"Unsupported statement node: {type(stmt)!r}")

    def _check_declaration(self, decl: VariableDeclaration) -> None:
        # Evaluate optional initializer BEFORE binding if we want strict C/Java check, or check initializer first:
        init_type: str | None = None
        if decl.initializer is not None:
            init_type = self._infer_expression(decl.initializer)

        existing_local = self.symbols.current_scope.lookup_local(decl.name)
        if existing_local is not None:
            self.summary["duplicate_declarations"] += 1
            self.issues.append(
                SemanticIssue(
                    category="DUPLICATE_DECLARATION",
                    message=(
                        f"Variable '{decl.name}' is already declared in scope "
                        f"'{self.symbols.current_scope.name}' (first declared at line "
                        f"{existing_local.line}, column {existing_local.column})"
                    ),
                    line=decl.line,
                    column=decl.column,
                    hint=f"Rename the second '{decl.name}' or assign to the existing variable without redeclaring its type.",
                )
            )
            decl.storage_name = existing_local.storage_name
        else:
            sym = self.symbols.declare(
                name=decl.name,
                var_type=decl.var_type,
                line=decl.line,
                column=decl.column,
            )
            assert sym is not None
            decl.storage_name = sym.storage_name

        if (
            init_type is not None
            and init_type != _ERROR_TYPE
            and init_type != decl.var_type
        ):
            self.summary["type_errors"] += 1
            self.issues.append(
                SemanticIssue(
                    category="TYPE_ERROR",
                    message=(
                        f"Cannot initialize variable '{decl.name}' of type '{decl.var_type}' "
                        f"with expression of type '{init_type}'"
                    ),
                    line=decl.line,
                    column=decl.column,
                    hint=f"Provide an initializer of type '{decl.var_type}' or change the declared type of '{decl.name}'.",
                )
            )

    def _check_assignment(self, assign: Assignment) -> None:
        sym = self.symbols.resolve(assign.target)
        rhs_type = self._infer_expression(assign.value)

        if sym is None:
            self.summary["undeclared_variables"] += 1
            self.issues.append(
                SemanticIssue(
                    category="UNDECLARED_VARIABLE",
                    message=f"Assignment to undeclared variable '{assign.target}'",
                    line=assign.line,
                    column=assign.column,
                    hint=f"Declare '{assign.target}' with 'int {assign.target};' or 'bool {assign.target};' before assigning to it.",
                )
            )
            return

        assign.target_type = sym.var_type
        assign.storage_name = sym.storage_name

        if rhs_type != _ERROR_TYPE and rhs_type != sym.var_type:
            self.summary["type_errors"] += 1
            self.issues.append(
                SemanticIssue(
                    category="TYPE_ERROR",
                    message=(
                        f"Incompatible types in assignment to '{assign.target}': "
                        f"expected '{sym.var_type}', got '{rhs_type}'"
                    ),
                    line=assign.line,
                    column=assign.column,
                    hint=f"Ensure the right-hand side expression evaluates to '{sym.var_type}'.",
                )
            )

    def _check_block(self, block: Block) -> None:
        scope = self.symbols.enter_block_scope()
        block.scope_name = scope.name
        try:
            for stmt in block.statements:
                self._check_statement(stmt)
        finally:
            self.symbols.exit_block_scope()

    def _check_if(self, stmt: IfStatement) -> None:
        cond_type = self._infer_expression(stmt.condition)
        if cond_type != _ERROR_TYPE and cond_type != "bool":
            self.summary["invalid_conditions"] += 1
            self.issues.append(
                SemanticIssue(
                    category="INVALID_CONDITION",
                    message=f"'if' condition must be of type 'bool', got '{cond_type}'",
                    line=stmt.condition.line,
                    column=stmt.condition.column,
                    hint="Use a boolean variable or comparison operator (e.g. 'x == 0', 'x < y') inside 'if (...)'.",
                )
            )
        self._check_block(stmt.then_block)
        if stmt.else_block is not None:
            self._check_block(stmt.else_block)

    def _check_while(self, stmt: WhileStatement) -> None:
        cond_type = self._infer_expression(stmt.condition)
        if cond_type != _ERROR_TYPE and cond_type != "bool":
            self.summary["invalid_conditions"] += 1
            self.issues.append(
                SemanticIssue(
                    category="INVALID_CONDITION",
                    message=f"'while' condition must be of type 'bool', got '{cond_type}'",
                    line=stmt.condition.line,
                    column=stmt.condition.column,
                    hint="Use a boolean expression (e.g. 'x <= 10') as the 'while (...)' loop guard.",
                )
            )
        self._check_block(stmt.body)

    def _check_print(self, stmt: PrintStatement) -> None:
        expr_type = self._infer_expression(stmt.expression)
        if expr_type != _ERROR_TYPE and expr_type not in ("int", "bool"):
            self.summary["type_errors"] += 1
            self.issues.append(
                SemanticIssue(
                    category="TYPE_ERROR",
                    message=f"'print' requires an 'int' or 'bool' expression, got '{expr_type}'",
                    line=stmt.expression.line,
                    column=stmt.expression.column,
                    hint="Pass a valid integer or boolean expression to 'print(...)'.",
                )
            )

    # ------------------------------------------------------------------
    # Expression type inference
    # ------------------------------------------------------------------

    def _infer_expression(self, expr: Expression) -> str:
        if isinstance(expr, IntegerLiteral):
            expr.inferred_type = "int"
            return "int"

        if isinstance(expr, BooleanLiteral):
            expr.inferred_type = "bool"
            return "bool"

        if isinstance(expr, Identifier):
            sym = self.symbols.resolve(expr.name)
            if sym is None:
                self.summary["undeclared_variables"] += 1
                self.issues.append(
                    SemanticIssue(
                        category="UNDECLARED_VARIABLE",
                        message=f"Use of undeclared variable '{expr.name}'",
                        line=expr.line,
                        column=expr.column,
                        hint=f"Declare '{expr.name}' before referencing it in an expression.",
                    )
                )
                expr.inferred_type = _ERROR_TYPE
                return _ERROR_TYPE
            expr.inferred_type = sym.var_type
            expr.storage_name = sym.storage_name
            return sym.var_type

        if isinstance(expr, UnaryExpression):
            operand_type = self._infer_expression(expr.operand)
            if operand_type == _ERROR_TYPE:
                expr.inferred_type = _ERROR_TYPE
                return _ERROR_TYPE

            if expr.operator == "-":
                if operand_type != "int":
                    self.summary["type_errors"] += 1
                    self.issues.append(
                        SemanticIssue(
                            category="TYPE_ERROR",
                            message=f"Unary '-' requires an 'int' operand, got '{operand_type}'",
                            line=expr.line,
                            column=expr.column,
                            hint="Apply unary negation '-' only to integer expressions, or use '!' for boolean negation.",
                        )
                    )
                    expr.inferred_type = _ERROR_TYPE
                    return _ERROR_TYPE
                expr.inferred_type = "int"
                return "int"

            if expr.operator == "!":
                if operand_type != "bool":
                    self.summary["type_errors"] += 1
                    self.issues.append(
                        SemanticIssue(
                            category="TYPE_ERROR",
                            message=f"Logical '!' requires a 'bool' operand, got '{operand_type}'",
                            line=expr.line,
                            column=expr.column,
                            hint="Apply logical negation '!' only to boolean expressions (e.g. '!(x == 0)').",
                        )
                    )
                    expr.inferred_type = _ERROR_TYPE
                    return _ERROR_TYPE
                expr.inferred_type = "bool"
                return "bool"

            raise ValueError(f"Unknown unary operator: {expr.operator!r}")

        if isinstance(expr, BinaryExpression):
            left_type = self._infer_expression(expr.left)
            right_type = self._infer_expression(expr.right)
            if left_type == _ERROR_TYPE or right_type == _ERROR_TYPE:
                expr.inferred_type = _ERROR_TYPE
                return _ERROR_TYPE

            op = expr.operator
            if op in ("+", "-", "*", "/"):
                if left_type != "int" or right_type != "int":
                    self.summary["type_errors"] += 1
                    self.issues.append(
                        SemanticIssue(
                            category="TYPE_ERROR",
                            message=(
                                f"Arithmetic operator '{op}' requires ('int', 'int') operands, "
                                f"got ('{left_type}', '{right_type}')"
                            ),
                            line=expr.line,
                            column=expr.column,
                            hint=f"Ensure both operands of '{op}' evaluate to 'int'.",
                        )
                    )
                    expr.inferred_type = _ERROR_TYPE
                    return _ERROR_TYPE
                expr.inferred_type = "int"
                return "int"

            if op in ("<", "<=", ">", ">="):
                if left_type != "int" or right_type != "int":
                    self.summary["type_errors"] += 1
                    self.issues.append(
                        SemanticIssue(
                            category="TYPE_ERROR",
                            message=(
                                f"Relational operator '{op}' requires ('int', 'int') operands, "
                                f"got ('{left_type}', '{right_type}')"
                            ),
                            line=expr.line,
                            column=expr.column,
                            hint=f"Compare two integer expressions with '{op}'.",
                        )
                    )
                    expr.inferred_type = _ERROR_TYPE
                    return _ERROR_TYPE
                expr.inferred_type = "bool"
                return "bool"

            if op in ("==", "!="):
                if left_type != right_type:
                    self.summary["type_errors"] += 1
                    self.issues.append(
                        SemanticIssue(
                            category="TYPE_ERROR",
                            message=(
                                f"Equality operator '{op}' requires matching operand types, "
                                f"got ('{left_type}', '{right_type}')"
                            ),
                            line=expr.line,
                            column=expr.column,
                            hint=f"Compare two 'int' values or two 'bool' values with '{op}'.",
                        )
                    )
                    expr.inferred_type = _ERROR_TYPE
                    return _ERROR_TYPE
                expr.inferred_type = "bool"
                return "bool"

            if op in ("&&", "||"):
                if left_type != "bool" or right_type != "bool":
                    self.summary["type_errors"] += 1
                    self.issues.append(
                        SemanticIssue(
                            category="TYPE_ERROR",
                            message=(
                                f"Logical operator '{op}' requires ('bool', 'bool') operands, "
                                f"got ('{left_type}', '{right_type}')"
                            ),
                            line=expr.line,
                            column=expr.column,
                            hint=f"Ensure both operands of '{op}' are boolean expressions.",
                        )
                    )
                    expr.inferred_type = _ERROR_TYPE
                    return _ERROR_TYPE
                expr.inferred_type = "bool"
                return "bool"

            raise ValueError(f"Unknown binary operator: {op!r}")

        raise TypeError(f"Unsupported expression node: {type(expr)!r}")


def analyze_program(program: Program, raise_on_error: bool = True) -> SemanticReport:
    """Convenience function validating a Program AST."""
    return SemanticAnalyzer().analyze(program, raise_on_error=raise_on_error)
