"""Abstract Syntax Tree (AST) node definitions and JSON serialization for Mini-Lang."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ASTNode:
    """Base class for all Mini-Lang AST nodes with 1-based source coordinates."""

    line: int
    column: int

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        raise NotImplementedError


class Statement(ASTNode):
    """Base class for statement AST nodes."""


@dataclass
class Expression(ASTNode):
    """Base class for expression AST nodes with optional semantic type annotation."""

    inferred_type: str | None = field(default=None, init=False, repr=True)

    def _with_annotations(
        self, base: dict[str, Any], include_annotations: bool
    ) -> dict[str, Any]:
        if include_annotations and self.inferred_type is not None:
            base["inferred_type"] = self.inferred_type
        base["line"] = self.line
        base["column"] = self.column
        return base


@dataclass
class Program(ASTNode):
    """Root AST node representing a complete Mini-Lang compilation unit."""

    statements: list[Statement]

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        return {
            "node": "Program",
            "statements": [
                stmt.to_dict(include_annotations=include_annotations)
                for stmt in self.statements
            ],
            "line": self.line,
            "column": self.column,
        }


@dataclass
class VariableDeclaration(Statement):
    """Variable declaration `int x;` or `bool ok;` (with optional `= expr`)."""

    var_type: str
    name: str
    initializer: Expression | None = None
    storage_name: str | None = field(default=None, init=False, repr=False)

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "node": "VariableDeclaration",
            "var_type": self.var_type,
            "name": self.name,
        }
        if self.initializer is not None:
            data["initializer"] = self.initializer.to_dict(
                include_annotations=include_annotations
            )
        if include_annotations and self.storage_name is not None:
            data["storage_name"] = self.storage_name
        data["line"] = self.line
        data["column"] = self.column
        return data


@dataclass
class Assignment(Statement):
    """Assignment statement `target = value;` aligned with course AST conventions."""

    target: str
    value: Expression
    target_type: str | None = field(default=None, init=False, repr=False)
    storage_name: str | None = field(default=None, init=False, repr=False)

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "node": "Assignment",
            "target": self.target,
            "value": self.value.to_dict(include_annotations=include_annotations),
        }
        if include_annotations:
            if self.target_type is not None:
                data["target_type"] = self.target_type
            if self.storage_name is not None:
                data["storage_name"] = self.storage_name
        data["line"] = self.line
        data["column"] = self.column
        return data


@dataclass
class Block(Statement):
    """Lexically scoped compound statement `{ stmt* }`."""

    statements: list[Statement]
    scope_name: str | None = field(default=None, init=False, repr=False)

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "node": "Block",
            "statements": [
                stmt.to_dict(include_annotations=include_annotations)
                for stmt in self.statements
            ],
        }
        if include_annotations and self.scope_name is not None:
            data["scope"] = self.scope_name
        data["line"] = self.line
        data["column"] = self.column
        return data


@dataclass
class IfStatement(Statement):
    """Conditional statement `if (condition) { ... } [else { ... }]`."""

    condition: Expression
    then_block: Block
    else_block: Block | None = None

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        data: dict[str, Any] = {
            "node": "IfStatement",
            "condition": self.condition.to_dict(
                include_annotations=include_annotations
            ),
            "then_block": self.then_block.to_dict(
                include_annotations=include_annotations
            ),
            "else_block": (
                self.else_block.to_dict(include_annotations=include_annotations)
                if self.else_block is not None
                else None
            ),
            "line": self.line,
            "column": self.column,
        }
        return data


@dataclass
class WhileStatement(Statement):
    """Loop statement `while (condition) { ... }`."""

    condition: Expression
    body: Block

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        return {
            "node": "WhileStatement",
            "condition": self.condition.to_dict(
                include_annotations=include_annotations
            ),
            "body": self.body.to_dict(include_annotations=include_annotations),
            "line": self.line,
            "column": self.column,
        }


@dataclass
class PrintStatement(Statement):
    """Output statement `print(expression);`."""

    expression: Expression

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        return {
            "node": "PrintStatement",
            "expression": self.expression.to_dict(
                include_annotations=include_annotations
            ),
            "line": self.line,
            "column": self.column,
        }


@dataclass
class BinaryExpression(Expression):
    """Infix binary operation `left operator right`."""

    operator: str
    left: Expression
    right: Expression

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        base: dict[str, Any] = {
            "node": "BinaryExpression",
            "operator": self.operator,
            "left": self.left.to_dict(include_annotations=include_annotations),
            "right": self.right.to_dict(include_annotations=include_annotations),
        }
        return self._with_annotations(base, include_annotations)


@dataclass
class UnaryExpression(Expression):
    """Prefix unary operation `!operand` or `-operand`."""

    operator: str
    operand: Expression

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        base: dict[str, Any] = {
            "node": "UnaryExpression",
            "operator": self.operator,
            "operand": self.operand.to_dict(include_annotations=include_annotations),
        }
        return self._with_annotations(base, include_annotations)


@dataclass
class Identifier(Expression):
    """Variable reference expression."""

    name: str
    storage_name: str | None = field(default=None, init=False, repr=False)

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        base: dict[str, Any] = {
            "node": "Identifier",
            "name": self.name,
        }
        if include_annotations and self.storage_name is not None:
            base["storage_name"] = self.storage_name
        return self._with_annotations(base, include_annotations)


@dataclass
class IntegerLiteral(Expression):
    """Non-negative decimal integer literal `[0-9]+`."""

    value: int

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        base: dict[str, Any] = {
            "node": "IntegerLiteral",
            "value": self.value,
        }
        return self._with_annotations(base, include_annotations)


@dataclass
class BooleanLiteral(Expression):
    """Boolean literal `true` or `false`."""

    value: bool

    def to_dict(self, include_annotations: bool = False) -> dict[str, Any]:
        base: dict[str, Any] = {
            "node": "BooleanLiteral",
            "value": self.value,
        }
        return self._with_annotations(base, include_annotations)
