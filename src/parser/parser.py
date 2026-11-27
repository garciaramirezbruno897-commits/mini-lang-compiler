"""LL(1) Recursive-Descent Syntactic Analyzer for Mini-Lang."""

from __future__ import annotations

from src.errors import MiniLangSyntaxError
from src.lexer.tokens import Token, TokenType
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


class Parser:
    """Recursive-descent parser matching the unambiguous LL(1) Mini-Lang CFG."""

    def __init__(self, tokens: list[Token]) -> None:
        self._tokens: list[Token] = list(tokens)
        if not self._tokens or self._tokens[-1].type != TokenType.EOF:
            eof_line = self._tokens[-1].line if self._tokens else 1
            eof_col = (
                self._tokens[-1].column + len(self._tokens[-1].value)
                if self._tokens
                else 1
            )
            self._tokens.append(Token(TokenType.EOF, "<EOF>", eof_line, eof_col))
        self._pos = 0

    def parse(self) -> Program:
        """Parse a complete Mini-Lang token stream into a Program AST."""
        first = self._current()
        statements: list[Statement] = []
        while not self._check(TokenType.EOF):
            statements.append(self._parse_statement())
        return Program(statements=statements, line=first.line, column=first.column)

    # ------------------------------------------------------------------
    # Statements
    # ------------------------------------------------------------------

    def _parse_statement(self) -> Statement:
        tok = self._current()

        if tok.type in (TokenType.INT, TokenType.BOOL):
            return self._parse_declaration()
        if tok.type == TokenType.IDENTIFIER:
            return self._parse_assignment()
        if tok.type == TokenType.IF:
            return self._parse_if_statement()
        if tok.type == TokenType.WHILE:
            return self._parse_while_statement()
        if tok.type == TokenType.PRINT:
            return self._parse_print_statement()
        if tok.type == TokenType.LBRACE:
            return self._parse_block()

        if tok.type == TokenType.ELSE:
            raise MiniLangSyntaxError(
                message="Unexpected 'else' without a matching preceding 'if' statement",
                line=tok.line,
                column=tok.column,
                expected="statement ('int', 'bool', identifier, 'if', 'while', 'print', or '{')",
                actual=tok.value,
                hint="Ensure 'else' immediately follows the closing '}' of an 'if' block.",
            )
        if tok.type == TokenType.RBRACE:
            raise MiniLangSyntaxError(
                message="Unexpected closing brace '}' at top level",
                line=tok.line,
                column=tok.column,
                expected="statement or end of file",
                actual=tok.value,
                hint="Remove the unmatched '}' or add the missing opening '{'.",
            )

        raise MiniLangSyntaxError(
            message=f"Expected start of statement, found '{tok.value}'",
            line=tok.line,
            column=tok.column,
            expected="statement ('int', 'bool', identifier, 'if', 'while', 'print', or '{')",
            actual=tok.value,
            hint="Statements must begin with a type keyword, variable assignment, control structure, 'print', or '{'.",
        )

    def _parse_declaration(self) -> VariableDeclaration:
        type_tok = self._advance()
        ident_tok = self._consume(
            TokenType.IDENTIFIER,
            expected="variable identifier after type keyword",
            hint=f"Provide a valid variable name after '{type_tok.value}', e.g. '{type_tok.value} count;'.",
        )
        initializer: Expression | None = None
        if self._match(TokenType.ASSIGN):
            initializer = self._parse_expression()

        self._consume(
            TokenType.SEMICOLON,
            expected="';' after variable declaration",
            hint=f"Terminate the declaration of '{ident_tok.value}' with a semicolon ';'.",
        )
        return VariableDeclaration(
            var_type=type_tok.value,
            name=ident_tok.value,
            initializer=initializer,
            line=type_tok.line,
            column=type_tok.column,
        )

    def _parse_assignment(self) -> Assignment:
        ident_tok = self._advance()
        self._consume(
            TokenType.ASSIGN,
            expected="'=' in assignment statement",
            hint=f"Assign a value using '=', e.g. '{ident_tok.value} = 0;'.",
        )
        value_expr = self._parse_expression()
        self._consume(
            TokenType.SEMICOLON,
            expected="';' after assignment expression",
            hint="Terminate the assignment statement with a semicolon ';'.",
        )
        return Assignment(
            target=ident_tok.value,
            value=value_expr,
            line=ident_tok.line,
            column=ident_tok.column,
        )

    def _parse_block(self) -> Block:
        lbrace = self._consume(
            TokenType.LBRACE,
            expected="'{' to open statement block",
            hint="Enclose the body in curly braces '{ ... }'.",
        )
        statements: list[Statement] = []
        while not self._check(TokenType.RBRACE) and not self._check(TokenType.EOF):
            statements.append(self._parse_statement())

        self._consume(
            TokenType.RBRACE,
            expected="'}' to close statement block",
            hint=f"Add a closing '}}' to match the block opened at line {lbrace.line}, column {lbrace.column}.",
        )
        return Block(statements=statements, line=lbrace.line, column=lbrace.column)

    def _parse_if_statement(self) -> IfStatement:
        if_tok = self._advance()
        self._consume(
            TokenType.LPAREN,
            expected="'(' after 'if'",
            hint="Enclose the 'if' condition in parentheses: 'if (condition) { ... }'.",
        )
        condition = self._parse_expression()
        self._consume(
            TokenType.RPAREN,
            expected="')' after 'if' condition",
            hint="Close the 'if' condition with ')'.",
        )
        then_block = self._parse_block()
        else_block: Block | None = None
        if self._match(TokenType.ELSE):
            if self._check(TokenType.IF):
                nested_if = self._parse_if_statement()
                else_block = Block(
                    statements=[nested_if],
                    line=nested_if.line,
                    column=nested_if.column,
                )
            else:
                else_block = self._parse_block()

        return IfStatement(
            condition=condition,
            then_block=then_block,
            else_block=else_block,
            line=if_tok.line,
            column=if_tok.column,
        )

    def _parse_while_statement(self) -> WhileStatement:
        while_tok = self._advance()
        self._consume(
            TokenType.LPAREN,
            expected="'(' after 'while'",
            hint="Enclose the 'while' condition in parentheses: 'while (condition) { ... }'.",
        )
        condition = self._parse_expression()
        self._consume(
            TokenType.RPAREN,
            expected="')' after 'while' condition",
            hint="Close the 'while' condition with ')'.",
        )
        body = self._parse_block()
        return WhileStatement(
            condition=condition,
            body=body,
            line=while_tok.line,
            column=while_tok.column,
        )

    def _parse_print_statement(self) -> PrintStatement:
        print_tok = self._advance()
        self._consume(
            TokenType.LPAREN,
            expected="'(' after 'print'",
            hint="Use function-like syntax for output: 'print(expr);'.",
        )
        expr = self._parse_expression()
        self._consume(
            TokenType.RPAREN,
            expected="')' after 'print' argument",
            hint="Close 'print(...)' with ')' followed by ';'.",
        )
        self._consume(
            TokenType.SEMICOLON,
            expected="';' after 'print(...)'",
            hint="Terminate 'print(...)' with a semicolon ';'.",
        )
        return PrintStatement(
            expression=expr,
            line=print_tok.line,
            column=print_tok.column,
        )

    # ------------------------------------------------------------------
    # Expressions (8-level precedence hierarchy, lowest to highest)
    # ------------------------------------------------------------------

    def _parse_expression(self) -> Expression:
        return self._parse_logical_or()

    def _parse_logical_or(self) -> Expression:
        expr = self._parse_logical_and()
        while self._check(TokenType.OR):
            op_tok = self._advance()
            right = self._parse_logical_and()
            expr = BinaryExpression(
                operator=op_tok.value,
                left=expr,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )
        return expr

    def _parse_logical_and(self) -> Expression:
        expr = self._parse_equality()
        while self._check(TokenType.AND):
            op_tok = self._advance()
            right = self._parse_equality()
            expr = BinaryExpression(
                operator=op_tok.value,
                left=expr,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )
        return expr

    def _parse_equality(self) -> Expression:
        expr = self._parse_relational()
        while self._check(TokenType.EQUAL) or self._check(TokenType.NOT_EQUAL):
            op_tok = self._advance()
            right = self._parse_relational()
            expr = BinaryExpression(
                operator=op_tok.value,
                left=expr,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )
        return expr

    def _parse_relational(self) -> Expression:
        expr = self._parse_additive()
        while self._current().type in (
            TokenType.LESS,
            TokenType.LESS_EQUAL,
            TokenType.GREATER,
            TokenType.GREATER_EQUAL,
        ):
            op_tok = self._advance()
            right = self._parse_additive()
            expr = BinaryExpression(
                operator=op_tok.value,
                left=expr,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )
        return expr

    def _parse_additive(self) -> Expression:
        expr = self._parse_multiplicative()
        while self._check(TokenType.PLUS) or self._check(TokenType.MINUS):
            op_tok = self._advance()
            right = self._parse_multiplicative()
            expr = BinaryExpression(
                operator=op_tok.value,
                left=expr,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )
        return expr

    def _parse_multiplicative(self) -> Expression:
        expr = self._parse_unary()
        while self._check(TokenType.STAR) or self._check(TokenType.SLASH):
            op_tok = self._advance()
            right = self._parse_unary()
            expr = BinaryExpression(
                operator=op_tok.value,
                left=expr,
                right=right,
                line=op_tok.line,
                column=op_tok.column,
            )
        return expr

    def _parse_unary(self) -> Expression:
        if self._check(TokenType.NOT) or self._check(TokenType.MINUS):
            op_tok = self._advance()
            operand = self._parse_unary()
            return UnaryExpression(
                operator=op_tok.value,
                operand=operand,
                line=op_tok.line,
                column=op_tok.column,
            )
        return self._parse_primary()

    def _parse_primary(self) -> Expression:
        tok = self._current()

        if tok.type == TokenType.NUMBER:
            self._advance()
            return IntegerLiteral(
                value=int(tok.value),
                line=tok.line,
                column=tok.column,
            )

        if tok.type == TokenType.TRUE:
            self._advance()
            return BooleanLiteral(value=True, line=tok.line, column=tok.column)

        if tok.type == TokenType.FALSE:
            self._advance()
            return BooleanLiteral(value=False, line=tok.line, column=tok.column)

        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(name=tok.value, line=tok.line, column=tok.column)

        if tok.type == TokenType.LPAREN:
            lparen = self._advance()
            inner = self._parse_expression()
            self._consume(
                TokenType.RPAREN,
                expected="')' to close parenthesized expression",
                hint=f"Add ')' to match '(' opened at line {lparen.line}, column {lparen.column}.",
            )
            return inner

        raise MiniLangSyntaxError(
            message=f"Expected expression operand, found '{tok.value}'",
            line=tok.line,
            column=tok.column,
            expected="integer literal, 'true', 'false', identifier, unary operator, or '('",
            actual=tok.value,
            hint="Provide a valid literal, variable name, or parenthesized subexpression.",
        )

    # ------------------------------------------------------------------
    # Token stream helpers
    # ------------------------------------------------------------------

    def _current(self) -> Token:
        return self._tokens[self._pos]

    def _check(self, token_type: TokenType) -> bool:
        return self._current().type == token_type

    def _match(self, token_type: TokenType) -> bool:
        if self._check(token_type):
            self._advance()
            return True
        return False

    def _advance(self) -> Token:
        tok = self._tokens[self._pos]
        if tok.type != TokenType.EOF:
            self._pos += 1
        return tok

    def _consume(
        self,
        token_type: TokenType,
        expected: str,
        hint: str,
    ) -> Token:
        tok = self._current()
        if tok.type == token_type:
            return self._advance()
        raise MiniLangSyntaxError(
            message=f"Expected {expected}, found '{tok.value}'",
            line=tok.line,
            column=tok.column,
            expected=expected,
            actual=tok.value,
            hint=hint,
        )


def parse_tokens(tokens: list[Token]) -> Program:
    """Convenience wrapper parsing a list of Tokens into a Program AST."""
    return Parser(tokens).parse()
