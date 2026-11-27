"""Regex/DFA-based lexical scanner for Mini-Lang with line and column tracking."""

from __future__ import annotations

import re
from typing import Any

from src.errors import LexicalError
from src.lexer.tokens import KEYWORDS, Token, TokenType

# Ordered lexical rules enforcing maximal munch (2-character operators precede 1-character prefixes).
_TOKEN_RULES: list[tuple[str, str]] = [
    ("SINGLE_COMMENT", r"//[^\n]*"),
    ("WHITESPACE", r"[ \t\r\n]+"),
    ("MALFORMED_NUMBER", r"[0-9]+[a-zA-Z_][a-zA-Z0-9_]*"),
    ("NUMBER", r"[0-9]+"),
    ("IDENTIFIER", r"[a-zA-Z_][a-zA-Z0-9_]*"),
    ("LESS_EQUAL", r"<="),
    ("GREATER_EQUAL", r">="),
    ("EQUAL", r"=="),
    ("NOT_EQUAL", r"!="),
    ("AND", r"&&"),
    ("OR", r"\|\|"),
    ("PLUS", r"\+"),
    ("MINUS", r"-"),
    ("STAR", r"\*"),
    ("SLASH", r"/"),
    ("LESS", r"<"),
    ("GREATER", r">"),
    ("NOT", r"!"),
    ("ASSIGN", r"="),
    ("SEMICOLON", r";"),
    ("COMMA", r","),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("LBRACE", r"\{"),
    ("RBRACE", r"\}"),
]

_MASTER_PATTERN = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in _TOKEN_RULES)
)


class Scanner:
    """Deterministic regex-driven scanner converting Mini-Lang source into tokens."""

    def __init__(self, source: str) -> None:
        self.source = source

    def tokenize(self) -> list[Token]:
        """Scan the entire input string and return an ordered list of Tokens."""
        tokens: list[Token] = []
        pos = 0
        length = len(self.source)
        line = 1
        column = 1

        while pos < length:
            # Handle multi-line block comments explicitly to report exact opening coordinates on error.
            if self.source.startswith("/*", pos):
                start_line, start_col = line, column
                end_idx = self.source.find("*/", pos + 2)
                if end_idx == -1:
                    raise LexicalError(
                        message="Unterminated multi-line block comment",
                        line=start_line,
                        column=start_col,
                        offending_text="/*",
                        hint="Close the multi-line comment with a matching '*/' before the end of file.",
                    )
                comment_text = self.source[pos : end_idx + 2]
                line, column = _advance_coordinates(comment_text, line, column)
                pos = end_idx + 2
                continue

            # Detect stray closing block-comment delimiter for clearer diagnostics.
            if self.source.startswith("*/", pos):
                raise LexicalError(
                    message="Unexpected block comment closing delimiter without matching '/*'",
                    line=line,
                    column=column,
                    offending_text="*/",
                    hint="Remove the stray '*/' or add an opening '/*' comment delimiter.",
                )

            match = _MASTER_PATTERN.match(self.source, pos)
            if match is None:
                bad_char = self.source[pos]
                hint = "Remove the invalid character or replace it with a valid Mini-Lang symbol."
                if bad_char == "&":
                    hint = "Bitwise '&' is not supported in Mini-Lang; use '&&' for logical AND."
                elif bad_char == "|":
                    hint = "Bitwise '|' is not supported in Mini-Lang; use '||' for logical OR."
                elif bad_char in ('"', "'"):
                    hint = "String and character literals are outside Mini-Lang scope; use 'int' or 'bool' values."
                raise LexicalError(
                    message="Unexpected character in source input",
                    line=line,
                    column=column,
                    offending_text=bad_char,
                    hint=hint,
                )

            kind = match.lastgroup
            lexeme = match.group()
            token_line, token_col = line, column
            line, column = _advance_coordinates(lexeme, line, column)
            pos = match.end()

            if kind in ("WHITESPACE", "SINGLE_COMMENT"):
                continue

            if kind == "MALFORMED_NUMBER":
                raise LexicalError(
                    message="Invalid numeric literal followed immediately by identifier characters",
                    line=token_line,
                    column=token_col,
                    offending_text=lexeme,
                    hint="Identifiers cannot begin with a digit; rename the identifier or separate tokens with an operator.",
                )

            assert kind is not None
            if kind == "IDENTIFIER":
                token_type = KEYWORDS.get(lexeme, TokenType.IDENTIFIER)
            else:
                token_type = TokenType(kind)

            tokens.append(
                Token(
                    type=token_type,
                    value=lexeme,
                    line=token_line,
                    column=token_col,
                )
            )

        return tokens


def _advance_coordinates(text: str, line: int, column: int) -> tuple[int, int]:
    """Update 1-based (line, column) coordinates after consuming `text`."""
    newlines = text.count("\n")
    if newlines == 0:
        return line, column + len(text)
    last_nl = text.rfind("\n")
    return line + newlines, len(text) - last_nl


def tokenize_source(source: str) -> list[Token]:
    """Convenience function to scan Mini-Lang source text into Tokens."""
    return Scanner(source).tokenize()


def tokens_to_list(tokens: list[Token]) -> list[dict[str, Any]]:
    """Serialize a list of Tokens into JSON-compatible dictionaries."""
    return [tok.to_dict() for tok in tokens]
