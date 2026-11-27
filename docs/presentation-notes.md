# Mini-Lang Compiler — Final Defense Speaker Notes & Live Demo Guide

**Course:** Theory of Computation (2026) — Universidad de las Américas Puebla (UDLAP)  
**Target Duration:** 8–10 minutes (plus Q&A)  
**Deck:** `docs/presentation.pptx` (10 slides)

---

## Pre-Presentation Terminal Setup (30 seconds before starting)

Open a clean terminal window in the repository root and verify everything is ready:

```bash
cd "/Users/brunogarciaramirez/Desktop/Teoria de la Computación"
python3 --version
git status
```

---

## Slide-by-Slide Speaker Script & Timing

### Slide 1 — Title & Project Scope (0:00 – 0:50)
- Introduce the integrative goal: translating an imperative high-level program (`program.src`) all the way to deterministic Three-Address Code (`program.tac`) and virtual-machine execution (`output.txt`).
- Emphasize that **all five stages**—Lexer, LL(1) Recursive-Descent Parser, Scoped Static Semantic Analyzer, TAC Code Generator, and TAC Runtime Interpreter—were engineered **100% from scratch** using only the Python 3 standard library.
- Highlight disciplined scope control: integer and boolean types, nested lexical blocks, `if/else`, `while`, and `print`, avoiding out-of-scope features (floats, objects, SSA register allocation) so every supported construct is formally specified and exhaustively tested.

### Slide 2 — Mini-Lang Overview & Formal Foundations (0:50 – 1:50)
- Connect each front-end compiler phase directly to the Chomsky hierarchy taught in class:
  1. **Regular Languages (`src/lexer`):** Token recognition via deterministic regular expressions and maximal munch, tracking exact 1-based `(line, column)` coordinates across single-line (`//`) and multi-line (`/* ... */`) comments.
  2. **Context-Free Grammars (`src/parser`):** Formal grammar $G = (V, \Sigma, P, \mathsf{Program})$ factored into an unambiguous LL(1) recursive-descent parser.
  3. **Context-Sensitive Static Semantics (`src/semantics`):** Nested symbol tables enforcing declaration-before-use, duplicate-declaration checks, and strict static type checking.

### Slide 3 — Unambiguous LL(1) Grammar & Static Typing Rules (1:50 – 2:45)
- Explain two key design choices in the grammar and type checker:
  - **Eliminating Dangling-Else Ambiguity:** Requiring braced `{ ... }` blocks on `if`, `else`, and `while` makes the grammar strictly unambiguous with 1-token lookahead while cleanly supporting `else if` chains.
  - **8-Level Precedence Stratification:** Unary `!` and `-` bind tightest, followed by `* /`, `+ -`, relational `< <= > >=`, equality `== !=`, `&&`, and `||`.
  - **Strict Nominal Typing:** Zero implicit `int <-> bool` coercions; `if` and `while` conditions strictly require `bool`.

### Slide 4 — End-to-End Five-Stage Compiler Pipeline Architecture (2:45 – 3:40)
- Walk left-to-right across the embedded `design-diagram.png`:
  - Data flows cleanly through immutable `Token` lists, structured `ASTNode` dataclasses, `SymbolTableManager` scope chains, `TACInstruction` objects, and `TACInterpreter`.
  - Point out the green dashed artifact path (`--emit-stages`): every run can persist `tokens.json`, `ast.json`, `semantic.json`, `program.tac`, and `output.txt`.
  - Point out the red fail-fast diagnostic bus: any lexical, syntactic, or semantic error halts compilation immediately with non-zero exit status **before** code generation.

### Slide 5 — Three-Address Code (TAC) Target IR & Virtual Machine (3:40 – 4:35)
- Summarize the linear TAC instruction set: copy (`x := y`), binary (`t1 := a + b`), unary (`t1 := !ok`, `t2 := -x`), labels (`L1:`), unconditional jump (`goto L1`), conditional jumps (`ifFalse c goto L1` and `if c goto L1`), and `print x`.
- Highlight the VM's dynamic safety guarantees: C-style integer division truncating toward zero, explicit division-by-zero runtime error, and a configurable `100,000`-step execution guard (`--max-steps`) to catch accidental infinite loops.

### Slide 6 — Live Demo 1: Static Semantic Error Detection (4:35 – 5:45)
Switch to the terminal and run **Live Demo 1** (type mismatch and invalid non-boolean condition):

```bash
# 1. Inspect the faulty program
cat tests/semantic_err/03_type_mismatch.src

# 2. Run the compiler (observe fail-fast diagnostics with line, column, category, and hint)
./scripts/compile.sh tests/semantic_err/03_type_mismatch.src

# 3. Optional second check: non-boolean condition in if/while
./scripts/compile.sh tests/semantic_err/04_bad_condition.src
```

- Point out how the compiler reports both line 5 (`total = flag;`) and line 6 (`5 + flag`), explains expected vs. actual types, gives a concrete fix hint, exits with code `1`, and refuses to emit invalid TAC.

### Slide 7 — Live Demo 2: Non-Trivial Program Execution (5:45 – 7:15)
Run **Live Demo 2A** (the exact `Proyecto-2026` benchmark) and **Live Demo 2B** (Euclidean GCD + Factorial):

```bash
# Demo 2A: Compile & execute Proyecto-2026 while emitting all stage artifacts
./scripts/compile.sh examples/proyecto_2026/program.src --emit-stages /tmp/demo_stages --run
cat /tmp/demo_stages/program.tac
cat /tmp/demo_stages/output.txt

# Demo 2B: Compile & run Euclidean GCD(48, 18) = 6 and 6! = 720
./scripts/compile.sh tests/integration/02_gcd_factorial.src -o /tmp/gcd_fact.tac
./scripts/run.sh /tmp/gcd_fact.tac
```

- Walk briefly through `/tmp/demo_stages/program.tac`: `L1:` loop header, `t1 := x <= 3`, `ifFalse t1 goto L2`, loop body updates, `t4 := sum == 6`, and final branch printing `6`.
- Show how `02_gcd_factorial.src` combines nested `if/else` inside `while`, iterative multiplication, and compound boolean assertions (`6`, `720`, `true`).

### Slide 8 — Common Bugs Encountered & Fixed During Development (7:15 – 8:10)
- Highlight the four concrete engineering lessons on the slide:
  1. **Shadowed Variables in Nested Blocks:** Fixed by allocating `x` for the outer variable and `x$1`, `x$2` for inner shadowed declarations in `SymbolTableManager`.
  2. **Error Cascades on Undeclared Variables:** Fixed via `<error>` sentinel type propagation so one missing declaration does not trigger spurious arithmetic type errors.
  3. **Negative Division Semantics:** Fixed by using `int(left / right)` truncation toward zero (`-7 / 2 == -3`) instead of Python's floor `//` (`-4`).
  4. **Inline TAC Label Parsing:** Disambiguated `L1: z := 1` from `x := 1` so both standalone and handout-style inline labels execute cleanly.

### Slide 9 — Testing Rigor & Evidence of Correctness (8:10 – 9:00)
Run the automated test suite live in the terminal (finishes in under 0.1 seconds):

```bash
python3 tests/run_tests.py
```

- Emphasize **18/18 end-to-end programs** (exceeding the 12-program minimum by 50%) and **28/28 isolated unit tests** = **46/46 passing checks**, backed by GitHub Actions CI across Python 3.9, 3.11, and 3.12.

### Slide 10 — Rubric Alignment & Key Takeaways (9:00 – 9:30)
- Conclude by connecting the deliverables (`src/`, `tests/`, `README.md`, `language-spec.pdf`, `project-handin.pdf`, `design-diagram.svg/.png`, `presentation.pptx`, and Git tag `v1.0`) directly to the course evaluation rubric, and invite questions.

---

## Alignment with Rubric / Evaluation Criteria

This presentation deck (`docs/presentation.pptx`) and speaker guide (`docs/presentation-notes.md`) directly satisfy the **Presentation & Defense**, **Interpretation of Results & Testing Rigor**, and **Solution Design & Justification** criteria in `Computer_Theory_final_project(1).pdf`. Specifically, they provide a structured 8–10 minute academic English narrative covering the formal Mini-Lang overview, full pipeline architecture, two reproducible live CLI demonstrations (one negative semantic error case and two non-trivial execution programs), authentic compiler bugs diagnosed and resolved during integration, and quantitative verification evidence across all 46 automated test checks.
