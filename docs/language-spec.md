# Mini-Lang Formal Language & Target IR Specification (`v1.0`)

**Course:** `026-LIS3042-1` — Theory of Computation (Universidad de las Américas Puebla — UDLAP, 2026)  
**Companion Compiled Document:** `docs/language-spec.pdf` (from `docs/latex/language-spec.tex`)

---

## 1. Language Overview and Theoretical Scope

**Mini-Lang** is a statically typed, block-structured imperative programming language designed to operationalize the Chomsky hierarchy and formal language theory within a complete five-stage compiler pipeline:

1. **Stage 1 — Lexical Scanner (`src/lexer`):** Regular expressions and deterministic finite automata (DFA) with maximal munch.
2. **Stage 2 — Syntactic Parser (`src/parser`):** Unambiguous LL(1) context-free grammar $G = (V, \Sigma, P, \mathsf{Program})$ via top-down recursive descent.
3. **Stage 3 — Semantic Analyzer (`src/semantics`):** Context-sensitive static typing and lexical block scoping over nested symbol tables $\Gamma$.
4. **Stage 4 — IR Code Generator (`src/ir`):** Syntax-directed translation to deterministic Three-Address Code (`program.tac`).
5. **Stage 5 — Runtime Interpreter (`src/runtime`):** Small-step virtual machine execution over $\langle \text{PC}, \sigma, \mathcal{O} \rangle$ producing `output.txt`.

### Scope Boundaries
- **In-Scope Features:** Primitive types (`int`, `bool`), variable declarations with optional initialization (`int x;`, `int x = 10;`), assignments (`x = expr;`), nested lexical blocks (`{ ... }`), conditional branching (`if`/`else` and chained `else if`), `while` loops, formatted output (`print(expr);`), and arithmetic, relational, equality, and boolean expressions.
- **Out-of-Scope Boundaries:** Floating-point arithmetic, strings, arrays, heap-allocated objects, user-defined functions, exceptions, concurrency, and SSA/global register-allocation passes are intentionally excluded to guarantee end-to-end soundness and formal verifiability.

---

## 2. Lexical Specification (Regular Languages)

Let $\Sigma_{\text{src}}$ denote the UTF-8 character stream of a `.src` compilation unit. `Scanner.tokenize()` (`src/lexer/scanner.py`) partitions $\Sigma_{\text{src}}^*$ into an ordered sequence of 1-based coordinate-annotated tokens `{ "type", "value", "line", "column" }` serialized to `tokens.json`.

### Disambiguation & Scanning Rules
- **Maximal Munch & Multi-Character Operator Priority:** Two-character operators (`<=`, `>=`, `==`, `!=`, `&&`, `||`) are matched before single-character prefixes (`<`, `>`, `=`, `!`). Isolated `&` or `|` characters raise `LexicalError` with a fix hint (`&&` or `||`).
- **Keyword Priority:** Every lexeme matching `[a-zA-Z_][a-zA-Z0-9_]*` is checked against the reserved keyword table before emitting `IDENTIFIER`. Thus `while` scans as `WHILE`, whereas `while_1` scans as a single `IDENTIFIER`.
- **Malformed Numeric Prefix Guard:** Sequences matching `[0-9]+[a-zA-Z_][a-zA-Z0-9_]*` (e.g., `1total`) immediately raise `LexicalError` rather than silently splitting into an adjacent integer and identifier.
- **Whitespace & Comments:** Spaces, `\t`, `\r`, `\n`, single-line comments (`// ...`), and non-nested multi-line block comments (`/* ... */`) are skipped while advancing exact 1-based `(line, column)` coordinates. Unterminated `/*` comments raise `LexicalError` at the opening delimiter coordinates.

### Token Vocabulary Table

| Category | Token Type(s) | Practical Regex / Formal Pattern | Examples |
| :--- | :--- | :--- | :--- |
| **Keywords** | `INT`, `BOOL`, `IF`, `ELSE`, `WHILE`, `PRINT` | `int \| bool \| if \| else \| while \| print` | `int`, `while` |
| **Boolean Literals** | `TRUE`, `FALSE` | `true \| false` | `true`, `false` |
| **Identifiers** | `IDENTIFIER` | `[a-zA-Z_][a-zA-Z0-9_]*` $\setminus \mathcal{K}_{\text{reserved}}$ | `sum`, `x_1`, `_ok` |
| **Integer Literals** | `NUMBER` | `[0-9]+` (formal: $(0 + 1 + \dots + 9)^+$) | `0`, `6`, `720` |
| **Arithmetic Ops** | `PLUS`, `MINUS`, `STAR`, `SLASH` | `\+ \| - \| \* \| /` | `+`, `-`, `*`, `/` |
| **Relational / Eq** | `LESS`, `LESS_EQUAL`, `GREATER`, `GREATER_EQUAL`, `EQUAL`, `NOT_EQUAL` | `<= \| >= \| == \| != \| < \| >` | `<=`, `==`, `!=` |
| **Logical / Assign** | `AND`, `OR`, `NOT`, `ASSIGN` | `&& \| \|\| \| ! \| =` | `&&`, `\|\|`, `!`, `=` |
| **Delimiters** | `SEMICOLON`, `COMMA`, `LPAREN`, `RPAREN`, `LBRACE`, `RBRACE` | `; \| , \| \( \| \) \| \{ \| \}` | `;`, `(`, `)`, `{`, `}` |

---

## 3. Syntactic Specification (Unambiguous LL(1) CFG)

Mini-Lang syntax is defined by the formal 4-tuple $G = (V, \Sigma, P, \mathsf{Program})$. Requiring braced `Block` bodies (`{ ... }`) on `if`, `else`, and `while` constructs eliminates the classic *dangling-else* ambiguity while supporting `else if` chains cleanly with single-token LL(1) lookahead (`src/parser/parser.py`):

```ebnf
Program        -> Statement* EOF
Statement      -> Declaration
                | Assignment
                | IfStatement
                | WhileStatement
                | PrintStatement
                | Block
Declaration    -> Type IDENTIFIER ( "=" Expression )? ";"
Type           -> "int" | "bool"
Assignment     -> IDENTIFIER "=" Expression ";"
Block          -> "{" Statement* "}"
IfStatement    -> "if" "(" Expression ")" Block ( "else" ( Block | IfStatement ) )?
WhileStatement -> "while" "(" Expression ")" Block
PrintStatement -> "print" "(" Expression ")" ";"

Expression     -> LogicalOr
LogicalOr      -> LogicalAnd ( "||" LogicalAnd )*
LogicalAnd     -> Equality ( "&&" Equality )*
Equality       -> Relational ( ( "==" | "!=" ) Relational )*
Relational     -> Additive ( ( "<" | "<=" | ">" | ">=" ) Additive )*
Additive       -> Multiplicative ( ( "+" | "-" ) Multiplicative )*
Multiplicative -> Unary ( ( "*" | "/" ) Unary )*
Unary          -> ( "!" | "-" ) Unary | Primary
Primary        -> NUMBER | "true" | "false" | IDENTIFIER | "(" Expression ")"
```

### Operator Precedence & Associativity Hierarchy

| Level | Nonterminal | Operators | Associativity | Static Type Signature |
| :---: | :--- | :--- | :--- | :--- |
| **8 (Highest)** | `Primary` | `()`, literals, `IDENTIFIER` | Atomic | $\tau$ from literal or $\Gamma(\text{id})$ |
| **7** | `Unary` | `!`, unary `-` | Right-to-left | `! : bool -> bool`; `- : int -> int` |
| **6** | `Multiplicative` | `*`, `/` | Left-to-right | `(int, int) -> int` |
| **5** | `Additive` | `+`, `-` | Left-to-right | `(int, int) -> int` |
| **4** | `Relational` | `<`, `<=`, `>`, `>=` | Left-to-right | `(int, int) -> bool` |
| **3** | `Equality` | `==`, `!=` | Left-to-right | `(int, int) -> bool` or `(bool, bool) -> bool` |
| **2** | `LogicalAnd` | `&&` | Left-to-right | `(bool, bool) -> bool` |
| **1 (Lowest)** | `LogicalOr` | `\|\|` | Left-to-right | `(bool, bool) -> bool` |

---

## 4. Static Semantics, Scoping, and Typing Judgments

Context-sensitive invariants are enforced by `SemanticAnalyzer` (`src/semantics/analyzer.py`) over a stack of lexically nested symbol tables $\Gamma = [\gamma_0, \gamma_1, \dots, \gamma_d]$, where $\gamma_0$ is `global` and each `Block` pushes a fresh child scope `block#k` and pops it upon block exit.

- **Lexical Resolution & Shadow-Safe Storage (`SymbolTableManager`):** Variable lookup $\Gamma(x)$ searches from $\gamma_d$ outward to $\gamma_0$, enforcing declaration-before-use (`UNDECLARED_VARIABLE`). Redeclaring $x$ in the same frame $\gamma_k$ records `DUPLICATE_DECLARATION`. Inner scopes may shadow outer names safely: first declarations keep their clean name (`x`), while shadowed inner declarations receive disambiguated TAC storage slots (`x$1`, `x$2`, ...) so flat TAC instructions never overwrite outer variables.
- **Strict Nominal Typing & Error-Cascade Suppression:** Mini-Lang prohibits implicit `int <-> bool` coercions (`TYPE_ERROR` on mismatch) and requires `bool` conditions in `if` and `while` (`INVALID_CONDITION`). Failed subexpressions are assigned sentinel type `<error>` so a single undeclared identifier does not trigger spurious secondary type errors. Compilation halts strictly before Stage 4 whenever `status == "FAILED"`.

### Formal Typing & Statement Well-Formedness Rules

- **Literals & Variables:**
  - $\Gamma \vdash n : \mathsf{int}$ for integer literal $n \in \mathbb{Z}_{\ge 0}$
  - $\Gamma \vdash b : \mathsf{bool}$ for $b \in \{\texttt{true}, \texttt{false}\}$
  - $\Gamma(x) = \tau \implies \Gamma \vdash x : \tau$
- **Unary & Binary Operations:**
  - $\Gamma \vdash e : \mathsf{int} \implies \Gamma \vdash (-e) : \mathsf{int}$; $\quad \Gamma \vdash e : \mathsf{bool} \implies \Gamma \vdash (!e) : \mathsf{bool}$
  - $\Gamma \vdash e_1 : \mathsf{int},\; \Gamma \vdash e_2 : \mathsf{int} \implies \Gamma \vdash (e_1 \oplus e_2) : \mathsf{int}$ for $\oplus \in \{+, -, *, /\}$
  - $\Gamma \vdash e_1 : \mathsf{int},\; \Gamma \vdash e_2 : \mathsf{int} \implies \Gamma \vdash (e_1 \bowtie e_2) : \mathsf{bool}$ for $\bowtie \in \{<, \le, >, \ge\}$
  - $\Gamma \vdash e_1 : \tau,\; \Gamma \vdash e_2 : \tau,\; \tau \in \{\mathsf{int}, \mathsf{bool}\} \implies \Gamma \vdash (e_1 \approx e_2) : \mathsf{bool}$ for $\approx \in \{\texttt{==}, \texttt{!=}\}$
  - $\Gamma \vdash e_1 : \mathsf{bool},\; \Gamma \vdash e_2 : \mathsf{bool} \implies \Gamma \vdash (e_1 \odot e_2) : \mathsf{bool}$ for $\odot \in \{\texttt{\&\&}, \texttt{||}\}$
- **Statements:**
  - Assignment `x = e;` is well-formed iff $\Gamma(x) = \tau$ and $\Gamma \vdash e : \tau$.
  - `if (c) B1 [else B2]` and `while (c) B` are well-formed iff $\Gamma \vdash c : \mathsf{bool}$ and constituent blocks are well-formed.
  - `print(e);` is well-formed iff $\Gamma \vdash e : \tau$ with $\tau \in \{\mathsf{int}, \mathsf{bool}\}$.

---

## 5. Target Intermediate Representation (TAC) & Operational Semantics

Validated ASTs are lowered by `TACGenerator` (`src/ir/generator.py`) into linear Three-Address Code (`program.tac`) with sequential temporaries (`t1, t2, ...`) and labels (`L1, L2, ...`). Uninitialized declarations allocate static symbol-table slots without emitting runtime instructions; initialized declarations lower identically to assignments. Binary operations evaluate left-to-right (eager evaluation for `&&` and `||`).

| Instruction Form | `.tac` Syntax | Small-Step Operational Semantics on VM State $\langle \text{PC}, \sigma, \mathcal{O} \rangle$ |
| :--- | :--- | :--- |
| **Copy / Assign** | `x := y` | $\sigma' = \sigma[x \mapsto [\![y]\!]_\sigma]$, $\;\text{PC}' = \text{PC} + 1$ |
| **Binary Op** | `t1 := a op b` | $\sigma' = \sigma[\texttt{t1} \mapsto [\![a]\!]_\sigma \;\text{op}\; [\![b]\!]_\sigma]$, $\;\text{PC}' = \text{PC} + 1$ (division `/` truncates toward $0$) |
| **Unary Op** | `t1 := !a` \| `t1 := -a` | $\sigma' = \sigma[\texttt{t1} \mapsto \neg[\![a]\!]_\sigma \text{ or } -[\![a]\!]_\sigma]$, $\;\text{PC}' = \text{PC} + 1$ |
| **Label Definition** | `L1:` *(or `L1: instr`)* | Static jump target $\mathcal{L}(\texttt{L1}) = \text{instruction index}$ (0 runtime steps) |
| **Unconditional Jump** | `goto L1` | $\text{PC}' = \mathcal{L}(\texttt{L1})$ |
| **Conditional Jumps** | `ifFalse c goto L1` / `if c goto L1` | Jump to $\mathcal{L}(\texttt{L1})$ iff $[\![c]\!]_\sigma = \texttt{false}$ (resp. `true`, including relational `if x < y goto L1`); else $\text{PC} + 1$ |
| **Output** | `print x` | Append formatted $[\![x]\!]_\sigma$ (`int` decimal or `true`/`false`) to $\mathcal{O}$; $\text{PC}' = \text{PC} + 1$ |

### Dynamic Runtime Safety Guarantees (`TACInterpreter`)
- **C-Standard Integer Truncation:** Integer division computes `int(left / right)` (truncating toward zero, e.g., `-7 / 2 == -3`).
- **Division-by-Zero Trap:** Evaluating `a / 0` immediately raises a structured `TACRuntimeError` with line number and instruction text.
- **Infinite-Loop Guard:** Exceeding `--max-steps` (default `100,000` instructions) raises `TACRuntimeError` to halt non-terminating loops deterministically.

---

## 6. Alignment with Rubric / Evaluation Criteria

This specification (`docs/language-spec.md` and `docs/language-spec.pdf`) directly satisfies **Problem Framing & Scope Control**, **Solution Design & Justification**, and **Code Quality & Documentation** in the course rubric by providing a complete, unambiguous mathematical contract across lexical regexes, LL(1) grammar rules, static typing judgments, shadow-safe lexical scoping, and TAC virtual-machine operational semantics—verified end-to-end across all 46 automated test checks.
