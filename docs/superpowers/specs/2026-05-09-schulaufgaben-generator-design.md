# Schulaufgaben-Generator — Design

- **Date:** 2026-05-09
- **Status:** Approved (brainstorming complete; pending implementation plan)
- **Owner:** Friedrich (`friedrich@cryptosolutions.de`)

## Goal

Build a stateless command-line tool that produces printable PDF practice sheets for German *Grundschule* (Klasse 1–4) arithmetic. Aimed at a parent or tutor who, with a single shell invocation, gets two paired PDFs: a blank worksheet to hand to the child, and a `-loesungen` answer key.

## Non-goals

The MVP intentionally excludes:

- Word problems (Sachaufgaben), units (Geld, Zeit, Längen, Gewichte), and geometry.
- Interactive / web UI, multi-child progress tracking, history, streaks.
- YAML/TOML preset files (CLI flags only).
- Plugin / entry-point extensibility (in-process registry only).
- Internationalisation (sheet content is German; CLI errors and code/comments are English).
- Custom fonts, colour, or themed sheets.

Each is a future-spec discussion, not an in-scope cleanup.

## Primary user & use case

A parent or private tutor wants to print one sheet of arithmetic practice for a Grundschule child. The user is comfortable in a terminal, drives the tool from `zsh`, and treats the output PDFs as one-shot artefacts (print, hand to child, discard). The tool is stateless: no profiles, no history, no config files. Reproducibility comes from `--seed`.

Representative invocation:

```sh
schulaufgaben generate -o klasse2-uebung --seed 42 --klasse 2 \
    plus:range=100,count=15,carry=mixed \
    minus:range=100,count=15,borrow=mixed
```

Produces `klasse2-uebung.pdf` (blank) and `klasse2-uebung-loesungen.pdf` (filled).

## Architecture overview

```
┌──────────────┐    ┌────────────────┐    ┌─────────────────┐    ┌───────────┐
│ argparse CLI │───▶│   Generator    │───▶│  Renderer       │───▶│   typst   │
│ (Python)     │    │   registry     │    │  (Python)       │    │  binary   │
│              │    │                │    │                 │    │           │
│ parses flags │    │ pure functions │    │ assembles JSON, │    │ produces  │
│ + section    │    │ (rng, params)  │    │ writes tempdir, │    │ both PDFs │
│ specs;       │    │ → list[Problem]│    │ invokes typst   │    │ via two   │
│ builds Rng   │    │                │    │ via subprocess  │    │ template  │
│ from --seed  │    │                │    │                 │    │ entry pts │
└──────────────┘    └────────────────┘    └─────────────────┘    └───────────┘
```

### Three hard seams

1. **CLI ↔ Domain.** The CLI parses argv, builds a seeded `random.Random`, resolves section specs into typed `Section` records, and hands the assembled `Worksheet` off. The CLI never touches problem math or PDFs.
2. **Generators ↔ Renderer.** Generators are pure: `(rng, params) -> list[Problem]`. They do no I/O, no subprocess calls, no rendering, and are the single source of truth for `answer` correctness.
3. **Python ↔ Typst.** Python serialises a `Worksheet` to a temp `data.json` and invokes `typst compile` once per output PDF, passing the JSON path via `--input data=<abs-path>`. The renderer is the only component that touches the file system or shells out.

### Invariants

- A given `(seed, sections)` pair produces byte-identical PDFs across runs (verified by smoke test).
- Every `Problem` has a `answer` field computed by its generator; the renderer never re-derives math.
- Generators never see the renderer; the renderer never re-derives answers. Layers fail independently.

## Data model

```python
# src/schulaufgaben/problem.py
from dataclasses import dataclass

@dataclass(frozen=True)
class Problem:
    prompt: str         # e.g. "23 + 45"  or  "7 · 8"  or  "23 : 5"
    answer: str         # e.g. "68"  or  "56"  or  "4 R 3"
    metadata: dict      # generator-specific (e.g. {"carry": True, "range": 100})

@dataclass(frozen=True)
class Section:
    type: str                    # generator name, e.g. "plus"
    title: str | None            # optional heading on the sheet
    problems: list[Problem]      # already generated, ready to render

@dataclass(frozen=True)
class Worksheet:
    title: str                   # e.g. "Klasse 2 — Übung 14"
    klasse: int | None           # 1..4, hints typesetting density in template
    sections: list[Section]
    seed: int                    # echoed into the PDF footer
```

`Problem.answer` is a `str` deliberately: preserves leading zeros, handles formats like `"4 R 3"`, and keeps the renderer a dumb passthrough.

## CLI grammar

```
schulaufgaben generate \
    [-o NAME]            # output basename; default: schulaufgaben-<seed>
    [--seed N]           # default: random.randint(0, 2**31-1); echoed into footer + filename
    [--klasse K]         # 1..4 (validated; other values error); hints typesetting density
    [--title TITLE]      # optional sheet title; default derived from sections
    <section>...         # one or more section specs

schulaufgaben list                 # lists registered problem types
schulaufgaben describe <type>      # prints parameters + valid ranges for <type>
```

`Section.title` is auto-derived from the generator name using a fixed German mapping: `plus` → `"Plus"`, `minus` → `"Minus"`, `einmaleins` → `"Einmaleins"`, `division` → `"Geteilt"`. v1 exposes no CLI flag to override per-section titles; sheets with a single section omit the section heading entirely (the sheet title is enough).

### Section spec

```
<type>:<k>=<v>[,<k>=<v>...]
```

- Comma-separated `k=v` pairs after the colon. No spaces inside a section spec.
- Per-generator parsing: each generator owns `parse_params(raw: dict[str, str])` and validates types and ranges.

### Examples

```sh
schulaufgaben generate -o k2 plus:range=100,count=30,carry=mixed
schulaufgaben generate -o k3 \
    einmaleins:rows=2-9,count=20 \
    division:divisor=2-9,count=20
schulaufgaben list
schulaufgaben describe einmaleins
```

### Outputs

`-o NAME` always produces both:

- `NAME.pdf` — blank worksheet (problems + answer space)
- `NAME-loesungen.pdf` — same problems, answers filled in

Both files always; no flag suppresses one.

### Boundary failure modes

- Unknown section type → CLI errors with a "did you mean …?" hint from the registry.
- Invalid parameter for a known generator → generator's parser raises a typed error; CLI prints `<type>: <message>`.
- Empty section list → CLI errors before invoking generators.
- `typst` missing on PATH → renderer raises with an install hint.

## Generators

### Generator protocol

```python
# src/schulaufgaben/generator.py
from typing import Protocol
import random

class Generator(Protocol):
    name: str                                       # registry key, e.g. "plus"

    def parse_params(self, raw: dict[str, str]) -> "Params": ...
    def describe(self) -> str: ...                  # human-readable schema
    def generate(self, rng: random.Random,
                 params: "Params") -> list[Problem]: ...
```

Each generator owns its parameter parsing — no central `if type == "plus"` dispatch. The CLI's section parser splits `type:k=v,k=v` into `(type, raw_dict)`, looks up the generator in the registry, and lets the generator validate `raw_dict` itself.

### Registry

`src/schulaufgaben/generator.py` exposes a module-level `REGISTRY: dict[str, Generator]`. Each generator module appends itself on import. `src/schulaufgaben/generators/__init__.py` imports every generator module so the registry self-populates when the package is imported.

### MVP generator set

#### `plus` — addition

| param | type | default | meaning |
|---|---|---|---|
| `range` | `10 \| 20 \| 100 \| 1000` | required | upper bound for both operands *and* the sum |
| `count` | `int` | required | number of problems |
| `carry` | `yes \| no \| mixed` | `mixed` | constrain Übertrag |

Constraint: `a + b ≤ range`. With `carry=yes`, rejection-sample until at least one column sum ≥ 10. With `carry=no`, all column sums < 10.

#### `minus` — subtraction

| param | type | default | meaning |
|---|---|---|---|
| `range` | `10 \| 20 \| 100 \| 1000` | required | upper bound for the minuend |
| `count` | `int` | required |  |
| `borrow` | `yes \| no \| mixed` | `mixed` | constrain Bündelung/Entbündeln |
| `negative_results` | `bool` | `false` | if false, ensure `a ≥ b` |

#### `einmaleins` — multiplication tables

| param | type | default | meaning |
|---|---|---|---|
| `rows` | range like `2-9`, list like `2,3,7`, or `all` | required | times tables to draw factors from |
| `count` | `int` | required |  |

Result symbol is `·` (German Grundschule convention). `7·8` and `8·7` are distinct prompts.

#### `division` — basic division

| param | type | default | meaning |
|---|---|---|---|
| `divisor` | range like `2-9` | required | which divisors |
| `count` | `int` | required |  |
| `with_remainder` | `bool` | `false` | allow `a : b = q R r` |
| `result_max` | `int` | `10` | cap on the quotient |

Dividend is computed as `divisor × quotient (+ remainder)` so problems are clean integers without rejection sampling. Prompt format is `"a : b"`; answer format is `"q"` or `"q R r"`.

### Cross-generator invariants

1. **No duplicate `prompt` within a section.** Rejection-sample with a retry budget. If `count` exceeds the distinct-problem space under the constraints, raise a typed error in `parse_params`'s post-validation (i.e. *before* generation runs).
2. **Every `Problem` has a generator-verified `answer`.** Tests re-derive answers from prompts and compare.
3. **Determinism.** Same `(rng-state, params)` ⇒ identical `list[Problem]`.

## Rendering (Python ↔ Typst)

### Data hand-off

Python serialises the `Worksheet` to a JSON file in a fresh `tempfile.TemporaryDirectory` and invokes Typst with `--input data=<abs-path>`. Templates do:

```typst
#let data = json(sys.inputs.data)
```

Two `subprocess.run` calls, one per output PDF, both reading the same `data.json` but compiling different entry templates. Tempdir is cleaned up on context exit; PDFs are written to absolute paths the user requested via `-o`.

### Template layout

```
templates/
├── lib.typ           # shared helpers: page setup, header, footer, problem cell
├── worksheet.typ     # entry: blank sheet (problems + answer space)
└── loesungen.typ     # entry: answer key (problems + filled answers)
```

`lib.typ` exports:

- `page-setup(klasse)` — A4, margins, font; font size scales with `klasse` (1 → larger, 4 → smaller).
- `header(title, klasse, name-line)` — title, klasse line, blank `Name: ___` line at the top of page 1.
- `footer(seed, when)` — small footer with the seed and the date the sheet was generated.
- `problem-cell(prompt, answer-or-blank)` — one cell of the problem grid; `answer-or-blank` is either a typeset answer string (loesungen) or a sized blank (worksheet).

Both entry templates iterate `data.sections`, optionally emit a section heading (only when the worksheet has more than one section), then lay out problems in a Typst `grid()`. Default column count derived from `klasse`: 4 columns for klasse 1, 3 for klasse 2–3, 2 for klasse 4. Page breaks are handled by Typst's natural flow.

Per-cell content differs between the two templates:

- `worksheet.typ`: `<prompt> = ____` (the blank is sized to fit the longest expected answer in the section, with extra room for child handwriting).
- `loesungen.typ`: `<prompt> = <answer>` (single line, no blank space, optimised for at-a-glance checking by the parent/tutor).

### Renderer responsibilities

The renderer (`src/schulaufgaben/render.py`) does — and only does:

1. **PATH check.** If `typst` is not found via `shutil.which`, raise `EnvironmentError` with an install hint.
2. **Serialise.** Convert dataclasses to plain dicts; write JSON with `ensure_ascii=False` so Umlauts pass through.
3. **Resolve template path.** Templates ship as package data inside `src/schulaufgaben/templates/` and are located via `importlib.resources`. They are copied into the tempdir alongside `data.json`; the tempdir is the `--root` for Typst.
4. **Invoke Typst twice.** Capture stderr; on non-zero exit, surface Typst's diagnostic verbatim.
5. **Return the two output paths.**

It does *not* do math, layout, formatting, retries, or sampling.

## Project layout

```
schulaufgaben-generator/
├── pyproject.toml          # uv-managed; ruff + pytest + basedpyright as dev deps
├── uv.lock
├── README.md               # short usage + install instructions
├── CLAUDE.md               # written after MVP exists; not part of v1 spec
├── docs/superpowers/specs/
│   └── 2026-05-09-schulaufgaben-generator-design.md
├── src/schulaufgaben/
│   ├── __init__.py
│   ├── __main__.py         # python -m schulaufgaben
│   ├── cli.py              # argparse: generate / list / describe subcommands
│   ├── problem.py          # Problem, Section, Worksheet dataclasses
│   ├── generator.py        # Generator protocol + REGISTRY
│   ├── generators/
│   │   ├── __init__.py     # imports each module so registry self-populates
│   │   ├── plus.py
│   │   ├── minus.py
│   │   ├── einmaleins.py
│   │   └── division.py
│   ├── render.py           # JSON serialisation + Typst subprocess
│   └── templates/          # package data; ships with the wheel
│       ├── lib.typ
│       ├── worksheet.typ
│       └── loesungen.typ
└── tests/
    ├── conftest.py         # `requires_typst` marker auto-skips when typst absent
    ├── test_plus.py
    ├── test_minus.py
    ├── test_einmaleins.py
    ├── test_division.py
    ├── test_cli.py
    └── test_render_smoke.py
```

## Stack & tooling

- **Python:** `>=3.12` (Protocol, dataclass, match, PEP 695 generics).
- **Runtime deps:** *none* — stdlib only (`argparse`, `random`, `dataclasses`, `json`, `subprocess`, `tempfile`, `importlib.resources`, `shutil`).
- **Dev deps:** `pytest`, `ruff` (lint + format), `basedpyright` (types).
- **Entry point:** `schulaufgaben = "schulaufgaben.cli:main"`. Installed via `uv tool install .`, runs from anywhere on PATH.
- **External runtime dep:** `typst` binary on PATH. Documented in README and checked at runtime by the renderer.

## Testing strategy

### Per-generator unit tests

One file per generator (`test_plus.py`, `test_minus.py`, `test_einmaleins.py`, `test_division.py`):

1. **Correctness.** For every emitted `Problem`, parse the `prompt`, recompute the expected result independently, assert it matches `answer`. The generator is *not* trusted to be self-consistent.
2. **Constraint compliance.** For a sweep of seeds, every problem respects `range`, `carry`/`borrow`, `negative_results`, etc.
3. **Determinism.** Same seed → same `list[Problem]`.
4. **Uniqueness.** No duplicate `prompt` within a section.
5. **Edge cases.** `count` exceeding the distinct-problem space → typed error in `parse_params`, before generation runs. Minimal `range` and minimal `rows` work.

### CLI tests (`test_cli.py`)

- Section-spec parser round-trips valid specs.
- Invalid specs (unknown type, malformed `k=v`, unknown param, out-of-range value) raise typed errors with clear messages.
- `list` and `describe` subcommands produce the expected output.

### Render smoke test (`test_render_smoke.py`)

Marked with the `requires_typst` pytest marker — registered in `pyproject.toml` under `[tool.pytest.ini_options]` `markers` and auto-skipped when `shutil.which("typst") is None` via `conftest.py`:

- Build a small `Worksheet` (e.g. 4 plus problems), run the renderer, assert both PDFs exist and are >0 bytes.
- Two invocations with the same seed produce byte-identical PDFs (reproducibility check at the system boundary).

## Out-of-scope (YAGNI list)

These are deliberately excluded from v1. Naming them prevents drift:

- Mixed problem types within a single section (sections are typed; mixing happens at sheet level via multiple section args).
- Sachaufgaben / word problems.
- Units (Geld, Zeit, Längen, Gewichte).
- Geometry (perimeter, area, shapes).
- Interactive / web UI.
- Multi-child progress tracking, history, streaks.
- YAML/TOML preset files.
- Plugin / entry-point extensibility.
- Internationalisation (sheet content is German; code/comments are English).
- Custom fonts beyond Typst defaults.
- Colour, decorations, themed sheets.
- Per-problem hints, scaffolding, or partial-credit answers.

Adding any of these is a scope discussion, not a cleanup commit.
