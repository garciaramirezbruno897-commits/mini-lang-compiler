"""Lexically scoped symbol table and storage-slot allocator for Mini-Lang."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Symbol:
    """Metadata for a declared variable in a specific lexical scope."""

    name: str
    var_type: str
    scope_name: str
    scope_depth: int
    storage_name: str
    line: int
    column: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.var_type,
            "scope": self.scope_name,
            "scope_depth": self.scope_depth,
            "storage_name": self.storage_name,
            "line": self.line,
            "column": self.column,
        }


@dataclass
class Scope:
    """Single lexical scope frame linked to its enclosing parent scope."""

    name: str
    depth: int
    parent: Scope | None = None
    symbols: dict[str, Symbol] = field(default_factory=dict)

    def lookup_local(self, name: str) -> Symbol | None:
        return self.symbols.get(name)

    def lookup(self, name: str) -> Symbol | None:
        scope: Scope | None = self
        while scope is not None:
            sym = scope.symbols.get(name)
            if sym is not None:
                return sym
            scope = scope.parent
        return None


class SymbolTableManager:
    """Manages nested lexical scopes and maps variables to collision-free TAC storage names."""

    def __init__(self) -> None:
        self.global_scope = Scope(name="global", depth=0, parent=None)
        self.current_scope = self.global_scope
        self._block_counter = 0
        self._allocated_storage: dict[str, int] = {}
        self.all_symbols: list[Symbol] = []

    def enter_block_scope(self) -> Scope:
        self._block_counter += 1
        child = Scope(
            name=f"block#{self._block_counter}",
            depth=self.current_scope.depth + 1,
            parent=self.current_scope,
        )
        self.current_scope = child
        return child

    def exit_block_scope(self) -> None:
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def declare(
        self,
        name: str,
        var_type: str,
        line: int,
        column: int,
    ) -> Symbol | None:
        """Declare `name` in the current scope, or return None if already declared locally."""
        if self.current_scope.lookup_local(name) is not None:
            return None

        # First declaration of `name` keeps its clean identifier for readable TAC (`x`, `sum`, `ok`).
        # Shadowed inner-scope declarations receive disambiguated storage slots (`x$1`, `x$2`, ...).
        count = self._allocated_storage.get(name, 0)
        storage_name = name if count == 0 else f"{name}${count}"
        self._allocated_storage[name] = count + 1

        sym = Symbol(
            name=name,
            var_type=var_type,
            scope_name=self.current_scope.name,
            scope_depth=self.current_scope.depth,
            storage_name=storage_name,
            line=line,
            column=column,
        )
        self.current_scope.symbols[name] = sym
        self.all_symbols.append(sym)
        return sym

    def resolve(self, name: str) -> Symbol | None:
        """Resolve `name` from the innermost active scope outward."""
        return self.current_scope.lookup(name)

    def to_list(self) -> list[dict[str, Any]]:
        return [sym.to_dict() for sym in self.all_symbols]
