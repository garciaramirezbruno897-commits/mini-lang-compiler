"""Unit tests for Stage 3: Semantic Analyzer (`src.semantics`)."""

from __future__ import annotations

import unittest

from src.errors import SemanticAnalysisError
from src.lexer import tokenize_source
from src.parser import parse_tokens
from src.semantics import analyze_program


def _analyze(src: str, raise_on_error: bool = True):
    ast = parse_tokens(tokenize_source(src))
    return analyze_program(ast, raise_on_error=raise_on_error)


class TestSemantics(unittest.TestCase):
    def test_valid_program_passes_and_annotates_types(self) -> None:
        src = """
        int x;
        bool ok;
        x = 2 + 3;
        ok = x == 5 && !false;
        if (ok) { print(x); }
        """
        report = _analyze(src)
        self.assertEqual(report.status, "PASSED")
        self.assertEqual(
            report.summary,
            {
                "undeclared_variables": 0,
                "duplicate_declarations": 0,
                "type_errors": 0,
                "invalid_conditions": 0,
            },
        )
        # Verify expression inferred_type in annotated AST
        assign_node = report.annotated_ast["statements"][2]
        self.assertEqual(assign_node["value"]["inferred_type"], "int")
        bool_assign = report.annotated_ast["statements"][3]
        self.assertEqual(bool_assign["value"]["inferred_type"], "bool")

    def test_undeclared_variable_detected_without_cascading_type_error(self) -> None:
        report = _analyze("int x;\nx = y + 1;", raise_on_error=False)
        self.assertEqual(report.status, "FAILED")
        self.assertEqual(report.summary["undeclared_variables"], 1)
        self.assertEqual(report.summary["type_errors"], 0)

    def test_duplicate_declaration_in_same_scope_fails(self) -> None:
        with self.assertRaises(SemanticAnalysisError) as ctx:
            _analyze("int a;\nbool a;")
        self.assertEqual(ctx.exception.issues[0].category, "DUPLICATE_DECLARATION")

    def test_lexical_shadowing_in_nested_scope_allocates_distinct_storage(self) -> None:
        src = """
        int x;
        x = 1;
        {
            bool x;
            x = true;
            print(x);
        }
        print(x);
        """
        report = _analyze(src)
        self.assertEqual(report.status, "PASSED")
        self.assertEqual(len(report.symbol_table), 2)
        self.assertEqual(report.symbol_table[0]["storage_name"], "x")
        self.assertEqual(report.symbol_table[1]["storage_name"], "x$1")

    def test_strict_operator_and_assignment_typing_errors(self) -> None:
        src = """
        int x;
        bool b;
        x = true;
        b = 1 + true;
        b = -true;
        x = !5;
        b = 5 == true;
        """
        report = _analyze(src, raise_on_error=False)
        self.assertEqual(report.status, "FAILED")
        self.assertEqual(report.summary["type_errors"], 5)

    def test_non_boolean_conditions_in_if_and_while(self) -> None:
        src = """
        int n;
        n = 1;
        if (n) { print(n); }
        while (n + 1) { n = 0; }
        """
        report = _analyze(src, raise_on_error=False)
        self.assertEqual(report.status, "FAILED")
        self.assertEqual(report.summary["invalid_conditions"], 2)


if __name__ == "__main__":
    unittest.main()
