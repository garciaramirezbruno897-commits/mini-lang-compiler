"""Unit tests for Stage 1: Lexical Analyzer (`src.lexer`)."""

from __future__ import annotations

import unittest

from src.errors import LexicalError
from src.lexer import TokenType, tokenize_source


class TestLexer(unittest.TestCase):
    def test_keywords_and_identifiers_maximal_munch(self) -> None:
        src = "int integer bool boolean if ifelse while while_1 print true false _ok"
        tokens = tokenize_source(src)
        expected_types = [
            TokenType.INT,
            TokenType.IDENTIFIER,
            TokenType.BOOL,
            TokenType.IDENTIFIER,
            TokenType.IF,
            TokenType.IDENTIFIER,
            TokenType.WHILE,
            TokenType.IDENTIFIER,
            TokenType.PRINT,
            TokenType.TRUE,
            TokenType.FALSE,
            TokenType.IDENTIFIER,
        ]
        self.assertEqual([t.type for t in tokens], expected_types)

    def test_all_operators_and_delimiters(self) -> None:
        src = "+ - * / < <= > >= == != && || ! = ; , ( ) { }"
        tokens = tokenize_source(src)
        expected_types = [
            TokenType.PLUS,
            TokenType.MINUS,
            TokenType.STAR,
            TokenType.SLASH,
            TokenType.LESS,
            TokenType.LESS_EQUAL,
            TokenType.GREATER,
            TokenType.GREATER_EQUAL,
            TokenType.EQUAL,
            TokenType.NOT_EQUAL,
            TokenType.AND,
            TokenType.OR,
            TokenType.NOT,
            TokenType.ASSIGN,
            TokenType.SEMICOLON,
            TokenType.COMMA,
            TokenType.LPAREN,
            TokenType.RPAREN,
            TokenType.LBRACE,
            TokenType.RBRACE,
        ]
        self.assertEqual([t.type for t in tokens], expected_types)

    def test_line_and_column_tracking_with_comments(self) -> None:
        src = (
            "// Header comment\n"
            "int x;\n"
            "/* multi-line\n"
            "   block comment */ x = 42;\n"
        )
        tokens = tokenize_source(src)
        self.assertEqual(len(tokens), 7)
        # `int` at line 2, col 1
        self.assertEqual((tokens[0].value, tokens[0].line, tokens[0].column), ("int", 2, 1))
        # `x` in assignment after block comment at line 4, col 21
        self.assertEqual((tokens[3].value, tokens[3].line, tokens[3].column), ("x", 4, 21))
        self.assertEqual((tokens[5].value, tokens[5].line, tokens[5].column), ("42", 4, 25))

    def test_unterminated_block_comment_raises_lexical_error(self) -> None:
        src = "int a;\n/* unclosed comment\na = 1;\n"
        with self.assertRaises(LexicalError) as ctx:
            tokenize_source(src)
        self.assertEqual(ctx.exception.line, 2)
        self.assertEqual(ctx.exception.column, 1)
        self.assertIn("Unterminated multi-line block comment", ctx.exception.message)

    def test_stray_closing_comment_raises_lexical_error(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize_source("int a; */")
        self.assertEqual(ctx.exception.line, 1)
        self.assertEqual(ctx.exception.column, 8)

    def test_malformed_number_identifier_rejected(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize_source("int 1total;")
        self.assertEqual(ctx.exception.offending_text, "1total")
        self.assertEqual(ctx.exception.column, 5)

    def test_single_ampersand_and_pipe_hints(self) -> None:
        with self.assertRaises(LexicalError) as ctx1:
            tokenize_source("a & b")
        self.assertIn("&&", ctx1.exception.hint or "")

        with self.assertRaises(LexicalError) as ctx2:
            tokenize_source("a | b")
        self.assertIn("||", ctx2.exception.hint or "")

    def test_invalid_character_diagnostic(self) -> None:
        with self.assertRaises(LexicalError) as ctx:
            tokenize_source("int x;\nx = $10;")
        self.assertEqual(ctx.exception.line, 2)
        self.assertEqual(ctx.exception.column, 5)
        self.assertEqual(ctx.exception.offending_text, "$")


if __name__ == "__main__":
    unittest.main()
