"""Unit tests for Stage 2: Syntactic Analyzer (`src.parser`)."""

from __future__ import annotations

import unittest

from src.errors import MiniLangSyntaxError
from src.lexer import tokenize_source
from src.parser import (
    Assignment,
    BinaryExpression,
    IfStatement,
    IntegerLiteral,
    UnaryExpression,
    VariableDeclaration,
    WhileStatement,
    parse_tokens,
)


def _parse(src: str):
    return parse_tokens(tokenize_source(src))


class TestParser(unittest.TestCase):
    def test_declaration_and_assignment_ast_json_shape(self) -> None:
        prog = _parse("int x;\nx = 1;")
        self.assertEqual(len(prog.statements), 2)
        decl = prog.statements[0]
        assign = prog.statements[1]
        self.assertIsInstance(decl, VariableDeclaration)
        self.assertIsInstance(assign, Assignment)

        assign_dict = assign.to_dict()
        self.assertEqual(assign_dict["node"], "Assignment")
        self.assertEqual(assign_dict["target"], "x")
        self.assertEqual(assign_dict["value"]["node"], "IntegerLiteral")
        self.assertEqual(assign_dict["value"]["value"], 1)

    def test_arithmetic_precedence_and_left_associativity(self) -> None:
        # 2 + 3 * 4 -> 2 + (3 * 4)
        prog = _parse("x = 2 + 3 * 4;")
        expr = prog.statements[0].value
        self.assertIsInstance(expr, BinaryExpression)
        self.assertEqual(expr.operator, "+")
        self.assertIsInstance(expr.left, IntegerLiteral)
        self.assertEqual(expr.right.operator, "*")

        # 10 - 4 - 2 -> (10 - 4) - 2
        prog2 = _parse("x = 10 - 4 - 2;")
        expr2 = prog2.statements[0].value
        self.assertEqual(expr2.operator, "-")
        self.assertIsInstance(expr2.left, BinaryExpression)
        self.assertEqual(expr2.left.operator, "-")
        self.assertEqual(expr2.right.value, 2)

    def test_boolean_precedence_and_unary_binding(self) -> None:
        # a || b && !c -> a || (b && (!c))
        prog = _parse("ok = a || b && !c;")
        expr = prog.statements[0].value
        self.assertEqual(expr.operator, "||")
        self.assertEqual(expr.right.operator, "&&")
        self.assertIsInstance(expr.right.right, UnaryExpression)
        self.assertEqual(expr.right.right.operator, "!")

    def test_if_else_and_while_structures(self) -> None:
        src = """
        while (x < 10) {
            if (x == 5) {
                print(x);
            } else {
                x = x + 1;
            }
        }
        """
        prog = _parse(src)
        self.assertEqual(len(prog.statements), 1)
        loop = prog.statements[0]
        self.assertIsInstance(loop, WhileStatement)
        inner_if = loop.body.statements[0]
        self.assertIsInstance(inner_if, IfStatement)
        self.assertIsNotNone(inner_if.else_block)

    def test_missing_semicolon_raises_syntax_error(self) -> None:
        with self.assertRaises(MiniLangSyntaxError) as ctx:
            _parse("int x\nx = 1;")
        self.assertEqual(ctx.exception.line, 2)
        self.assertIn("';'", ctx.exception.message)

    def test_unbraced_if_body_raises_syntax_error(self) -> None:
        with self.assertRaises(MiniLangSyntaxError) as ctx:
            _parse("if (true) x = 1;")
        self.assertIn("'{'", ctx.exception.message)

    def test_unmatched_else_raises_syntax_error(self) -> None:
        with self.assertRaises(MiniLangSyntaxError) as ctx:
            _parse("else { x = 1; }")
        self.assertIn("Unexpected 'else'", ctx.exception.message)

    def test_unclosed_parenthesis_raises_syntax_error(self) -> None:
        with self.assertRaises(MiniLangSyntaxError) as ctx:
            _parse("x = (1 + 2;")
        self.assertIn("')'", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
