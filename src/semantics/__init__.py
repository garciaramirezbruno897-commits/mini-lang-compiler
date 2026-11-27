"""Semantic analysis package for Mini-Lang."""

from __future__ import annotations

from src.semantics.analyzer import SemanticAnalyzer, SemanticReport, analyze_program
from src.semantics.symbol_table import Scope, Symbol, SymbolTableManager

__all__ = [
    "Scope",
    "SemanticAnalyzer",
    "SemanticReport",
    "Symbol",
    "SymbolTableManager",
    "analyze_program",
]
