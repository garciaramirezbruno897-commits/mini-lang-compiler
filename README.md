# Mini-Lang Compiler: From Source to Execution (`v1.0`)

A complete, modular, five-stage imperative language compiler and Three-Address Code (TAC) virtual machine built **100% from scratch** in **Python 3** (standard library only, compatible with Python 3.9–3.13 with zero external runtime dependencies).

Developed as the integrative final project for **Theory of Computation** (Universidad de las Américas Puebla — UDLAP, 2026).

---

## 1. Architecture Overview & Pipeline Flow

The compiler operationalizes core concepts from Theory of Computation—regular expressions and DFAs, unambiguous LL(1) context-free grammars, lexically scoped static type environments, syntax-directed IR translation, and small-step operational semantics—across five decoupled stages orchestrated by `src/pipeline.py`:

```text
program.src
  │
  ▼  Stage 1: Lexical Analyzer (src/lexer)          ──► tokens.json
  ▼  Stage 2: LL(1) Syntactic Parser (src/parser)   ──► ast.json
  ▼  Stage 3: Semantic Analyzer (src/semantics)     ──► semantic.json
  ▼  Stage 4: TAC Code Generator (src/ir)           ──► program.tac
  ▼  Stage 5: TAC Runtime Interpreter (src/runtime) ──► output.txt
```

Visual architecture diagrams are available in both vector and high-resolution raster formats at `docs/design-diagram.svg` and `docs/design-diagram.png`. Formal specifications and executive verification reports are compiled in `docs/language-spec.pdf` and `docs/project-handin.pdf`.

---

## 2. Repository Structure

```text
.
├── src/
│   ├── errors.py              # Unified diagnostic hierarchy (line, column, category, hint)
│   ├── pipeline.py            # End-to-end 5-stage compiler orchestrator & artifact writer
│   ├── lexer/                 # Stage 1: Regex/DFA maximal-munch scanner
│   ├── parser/                # Stage 2: Unambiguous LL(1) recursive-descent parser & AST nodes
│   ├── semantics/             # Stage 3: Nested lexical symbol tables & static type checker
│   ├── ir/                    # Stage 4: Deterministic Three-Address Code (TAC) generator
│   └── runtime/               # Stage 5: TAC interpreter / virtual machine
├── scripts/
│   ├── compile.py / compile.sh # CLI compiler: .src -> .tac (supports --emit-stages & --run)
│   └── run.py / run.sh         # CLI TAC VM runner: .tac -> stdout / output.txt
├── examples/
│   └── proyecto_2026/         # Verified 6-file stage trace for the Proyecto-2026 benchmark
├── tests/
│   ├── basic/                 # 4 foundational programs (.src, golden .tac, golden .out)
│   ├── control_flow/          # 4 branching & looping programs (.src, golden .tac, golden .out)
│   ├── semantic_err/          # 7 negative error-diagnostic tests (.src, expected .err)
│   ├── integration/           # 3 multi-feature algorithmic benchmarks (.src, .tac, .out)
│   ├── unit/                  # 28 isolated unittest cases covering every compiler module
│   └── run_tests.py           # Automated E2E golden-file + negative + unit test runner
├── docs/
│   ├── README.md              # Synchronized documentation copy
│   ├── language-spec.pdf      # 3-page formal Language & TAC IR Specification (from LaTeX)
│   ├── project-handin.pdf     # 2-page Executive Hand-In Report & Rubric Mapping (from LaTeX)
│   ├── latex/                 # LaTeX sources (language-spec.tex, project-handin.tex)
│   ├── design-diagram.svg     # Crisp vector compiler pipeline & error-bus diagram
│   ├── design-diagram.png     # High-resolution (3200x1760) raster pipeline diagram
│   ├── presentation.pptx      # 10-slide English defense presentation deck
│   └── presentation-notes.md  # 8–10 minute defense script & live demo commands
└── .github/workflows/ci.yml   # GitHub Actions matrix CI (Python 3.9, 3.11, 3.12)
```

---

## 3. Build, Run & CLI Usage Instructions

### Prerequisites
- **Python 3.9+** (uses only the Python standard library; no `pip install` or compilation step is required to run the compiler, VM, or test suite).

### Compile a `.src` Program to `.tac`
```bash
./scripts/compile.sh examples/proyecto_2026/program.src -o out.tac
# Equivalent Python invocation:
python3 scripts/compile.py examples/proyecto_2026/program.src -o out.tac
```

### Emit All 5 Stage Artifacts & Execute Immediately
```bash
./scripts/compile.sh examples/proyecto_2026/program.src \
  --emit-stages examples/proyecto_2026 \
  --run
```
This writes `tokens.json`, `ast.json`, `semantic.json`, `program.tac`, and `output.txt` into the target directory and streams program output to `stdout`.

### Execute a Standalone `.tac` File
```bash
./scripts/run.sh out.tac
./scripts/run.sh out.tac -o output.txt --max-steps 100000
```

### Run the Complete Automated Test Suite
```bash
python3 tests/run_tests.py
```

---

## 4. Module-by-Module Interface Contracts

| Stage & Package | Input Contract | Output Contract | Key Invariants & Error Handling |
| :--- | :--- | :--- | :--- |
| **1. Lexer** (`src/lexer`) | UTF-8 source string (`str`) | `list[Token]` (`tokens.json`) | Maximal munch; keywords take priority over `IDENTIFIER`; tracks 1-based `(line, column)`; skips `//` and `/* ... */`; raises `LexicalError` on invalid chars, `1total` malformed numbers, or unclosed `/*`. |
| **2. Parser** (`src/parser`) | `list[Token]` | `Program` AST (`ast.json`) | Unambiguous LL(1) recursive descent; 8-level operator precedence; mandatory `{ ... }` blocks prevent dangling-else ambiguity; raises `MiniLangSyntaxError` with expected token, actual token, and hint. |
| **3. Semantics** (`src/semantics`) | `Program` AST | `SemanticReport` (`semantic.json`) + typed AST | Enforces declare-before-use, no duplicate declarations in same scope, strict nominal typing (`int` vs `bool`), and `bool` guards in `if`/`while`; maps shadowed variables to `x$1`, `x$2`; raises `SemanticAnalysisError` before CodeGen on any violation. |
| **4. TAC CodeGen** (`src/ir`) | Validated & typed `Program` AST | `list[TACInstruction]` + `.tac` text (`program.tac`) | Deterministic sequential temporaries (`t1, t2, ...`) and labels (`L1, L2, ...`); pure static declarations emit zero instructions; side-effect-free eager lowering of expressions. |
| **5. Runtime VM** (`src/runtime`) | `.tac` file or string | `ExecutionResult` (`output.txt` + memory map) | Supports standalone (`L1:`) and inline (`L1: z := 1`) labels, `ifFalse` and `if` jumps; truncates integer division toward zero; raises `TACRuntimeError` on division by zero, uninitialized read, or exceeding `--max-steps`. |

---

## 5. Three-Address Code (TAC) Instruction Set Specification

| Category | Syntax Pattern | Example(s) | Operational Meaning |
| :--- | :--- | :--- | :--- |
| **Copy / Assign** | `<dest> := <operand>` | `x := 1`, `sum := t2`, `ok := true` | Evaluates `<operand>` (literal, variable, or temp) and stores it in `<dest>`. |
| **Binary Op** | `<dest> := <lhs> <op> <rhs>` | `t1 := a + 3`, `t2 := x <= 3`, `t3 := p && q` | Applies `<op>` $\in \{+, -, *, /, <, <=, >, >=, ==, !=, \&\&, \|\|\}$ and stores result in `<dest>`. Division `/` truncates toward zero. |
| **Unary Op** | `<dest> := <op><operand>` | `t1 := !ok`, `t2 := -x` | Applies logical negation `!` (`bool -> bool`) or arithmetic negation `-` (`int -> int`). |
| **Label** | `<label>:` *(or `<label>: <instr>`)* | `L1:`, `L1: z := 1` | Marks an instruction target for unconditional or conditional jumps (consumes 0 VM steps). |
| **Goto** | `goto <label>` | `goto L2` | Unconditionally sets the VM program counter `PC` to `<label>`. |
| **Cond. Jump (False)** | `ifFalse <cond> goto <label>` | `ifFalse t1 goto L2` | Canonical branch emitted by `TACGenerator`: jumps to `<label>` iff `<cond>` evaluates to `false`. |
| **Cond. Jump (True)** | `if <cond> goto <label>` / `if <lhs> <relop> <rhs> goto <label>` | `if ok goto L1`, `if x < y goto L1` | Jumps to `<label>` iff `<cond>` (or `<lhs> <relop> <rhs>`) evaluates to `true`. |
| **Output** | `print <operand>` | `print sum`, `print 0` | Appends decimal integer or lowercase `true`/`false` line to `stdout` / `output.txt`. |

---

## 6. Worked Examples (Stage-by-Stage Traces)

### Worked Example 1: Arithmetic Assignment (Course Handout Example)

**Source (`program.src`):**
```c
int a;
int x;
a = 4;
x = a + 3;
print(x);
```
- **Stage 1 (`tokens.json` excerpt):** `INT("int")`, `IDENTIFIER("a")`, `SEMICOLON(";")`, ..., `IDENTIFIER("x")`, `ASSIGN("=")`, `IDENTIFIER("a")`, `PLUS("+")`, `NUMBER("3")`, `SEMICOLON(";")`, ...
- **Stage 2 (`ast.json` excerpt for `x = a + 3;`):**
  `Assignment(target="x", value=BinaryExpression(operator="+", left=Identifier("a"), right=IntegerLiteral(3)))`
- **Stage 3 (`semantic.json` summary):** `PASSED` — `a: int (global)`, `x: int (global)`, `a + 3 : int`.
- **Stage 4 (`program.tac`):**
  ```text
  a := 4
  t1 := a + 3
  x := t1
  print x
  ```
- **Stage 5 (`output.txt`):** `7`

---

### Worked Example 2: Conditional `if / else` (Course Handout Example)

**Source (`program.src`):**
```c
int x = 3;
int y = 7;
int z;
if (x < y) {
    z = 1;
} else {
    z = 0;
}
print(z);
```
- **Stage 2 (`ast.json` structure):** `IfStatement(condition=BinaryExpression("<", Identifier("x"), Identifier("y")), then_block=Block([Assignment("z", 1)]), else_block=Block([Assignment("z", 0)]))`
- **Stage 3 (`semantic.json`):** `PASSED` — condition `x < y` inferred as `bool`; both branches assign `int` to `z`.
- **Stage 4 (`program.tac` — Canonical Generator Output):**
  ```text
  x := 3
  y := 7
  t1 := x < y
  ifFalse t1 goto L1
  z := 1
  goto L2
  L1:
  z := 0
  L2:
  print z
  ```
  *(Note: `TACInterpreter` also natively executes the handout's compact relational-jump form `if x < y goto L1` / `z := 0` / `goto L2` / `L1: z := 1` / `L2:`—verified in `tests/unit/test_ir_and_runtime.py`.)*
- **Stage 5 (`output.txt`):** `1`

---

### Worked Example 3: Complete `Proyecto-2026` Loop & Verification Benchmark

All 6 verified artifacts for this benchmark are stored in `examples/proyecto_2026/`:

**Source (`examples/proyecto_2026/program.src`):**
```c
int x;
int sum;
bool ok;

x = 1;
sum = 0;

while (x <= 3) {
    sum = sum + x;
    x = x + 1;
}

ok = sum == 6;

if (ok) {
    print(sum);
} else {
    print(0);
}
```
- **Stage 1 (`tokens.json`):** 62 tokens with exact 1-based line and column coordinates.
- **Stage 2 (`ast.json`):** Root `Program` with 8 top-level statements (`3 VariableDeclaration`, `2 Assignment`, `1 WhileStatement`, `1 Assignment`, `1 IfStatement`).
- **Stage 3 (`semantic.json`):**
  ```text
  SEMANTIC ANALYSIS: PASSED
  Undeclared variables: 0
  Duplicate declarations: 0
  Type errors: 0
  Invalid conditions: 0
  ```
- **Stage 4 (`examples/proyecto_2026/program.tac`):**
  ```text
  x := 1
  sum := 0
  L1:
  t1 := x <= 3
  ifFalse t1 goto L2
  t2 := sum + x
  sum := t2
  t3 := x + 1
  x := t3
  goto L1
  L2:
  t4 := sum == 6
  ok := t4
  ifFalse ok goto L3
  print sum
  goto L4
  L3:
  print 0
  L4:
  ```
- **Stage 5 (`examples/proyecto_2026/output.txt`):** `6` (executed in 30 VM steps).

---

## 7. Error Handling Philosophy, Scope Boundaries & Limitations

- **Fail-Fast Structured Diagnostics:** Lexical and syntactic errors fail immediately at the offending coordinate with an actionable `Hint`. Static semantic analysis traverses the full AST to report all independent variable/type/condition errors in a single pass—suppressing secondary cascades via a sentinel `<error>` type—and halts before IR generation whenever `status == "FAILED"`.
- **Scope Boundaries & Known Limitations:**
  1. Mini-Lang supports arbitrarily large signed integers (via Python `int` in runtime storage) and booleans (`true`, `false`); floating-point numbers, strings, arrays, and user-defined functions/procedures are intentionally out of scope.
  2. Multi-line comments (`/* ... */`) are non-nesting, matching standard C/Java lexical rules.
  3. Logical `&&` and `||` lower to eager three-address binary instructions (`t := a && b`), which is observationally equivalent to short-circuiting for all total expressions without division by zero on the right-hand operand.
  4. High-level optimization passes (constant folding, dead-code elimination, SSA register allocation) are omitted so generated `.tac` remains a transparent, 1-to-1 structural lowering of the validated AST.

---

## 8. Alignment with Rubric / Evaluation Criteria

This `README.md` and the accompanying codebase directly fulfill every evaluation criterion in `Computer_Theory_final_project(1).pdf`:
- **Functional Correctness:** Verified end-to-end across **18 Mini-Lang programs** (`4 basic`, `4 control_flow`, `7 negative diagnostics`, `3 integration`) and **28 isolated unit tests** (`46/46` passing checks via `python3 tests/run_tests.py`).
- **Problem Framing & Scope Control:** Explicitly separates in-scope imperative constructs from out-of-scope features and documents comment, division, evaluation, and step-limit semantics.
- **Solution Design & Justification:** Documents module contracts, unambiguous braced LL(1) grammar design, shadow-safe storage allocation (`x$1`), and deterministic TAC lowering.
- **Application of Tools, Code Quality & Documentation:** Provides zero-dependency Python/shell CLIs (`compile.sh`, `run.sh`), GitHub Actions CI (`ci.yml`), formal LaTeX PDFs, vector/raster diagrams, defense slides, and clean milestone-based Git history tagged at `v1.0`.
