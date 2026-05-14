# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Stateless CLI that generates Grundschule (Klasse 1–4) arithmetic practice PDFs as paired worksheet/Lösungen files. German output, English code.

The full design and the YAGNI list (what is deliberately *not* in v1) are in `docs/superpowers/specs/2026-05-09-schulaufgaben-generator-design.md` — read that before proposing scope expansions.

## Common commands

```sh
uv sync --all-extras           # bootstrap the venv
uv run pytest -v               # full test suite (typst-marked tests skip when typst is absent)
uv run pytest tests/test_plus.py -v   # one generator's tests
uv run ruff check .
uv run ruff format --check .
uv run basedpyright
uv run schulaufgaben list      # try the CLI from the venv
```

## Architecture (the seams that matter)

- **`src/schulaufgaben/generator.py`** — `Generator` Protocol + module-level `REGISTRY`. `get(name)` returns a generator with a `did-you-mean` suggestion on miss.
- **`src/schulaufgaben/generators/*.py`** — one file per problem type (`plus`, `minus`, `einmaleins`, `division`). Each is a pure function `(rng, params) -> list[Problem]` and registers itself on import. They never touch I/O or rendering. `plus.py` and `minus.py` precompute `_CARRY_CAPACITY` / `_BORROW_CAPACITY` dicts at import — closed-form heuristics overestimate `yes`/`no` for small ranges, breaking the fail-fast contract. `plus`/`minus` sample uniformly over the triangle of valid `(a, b)` pairs via rejection sampling (sample both operands independently in `[0, range]`, retry if the constraint fails); the older "sample `a` then `b` in the remaining range" pattern biased the joint distribution. `einmaleins` and `division` both take a `factors` parameter that applies symmetrically to *both* picked operands (both factors of the product for `einmaleins`; both divisor and quotient for `division`, with the dividend computed) — capacity is `len(factors)²` without remainder.
- **`src/schulaufgaben/render.py`** — only place that knows about Typst. Serialises `Worksheet` → JSON, injects today's date as `data.generated`, copies templates into a tempdir, runs `typst compile` twice (once per output PDF) with `SOURCE_DATE_EPOCH=0` for byte-deterministic output. The `--input data=data.json` is a *relative* basename — Typst joins `--root` with it.
- **`src/schulaufgaben/templates/{lib,worksheet,loesungen}.typ`** — package-data Typst templates. Layout helpers in `lib.typ`; the two entry points share data and differ only in per-cell rendering. Single-section worksheets suppress the section heading via `if data.sections.len() > 1` in the entry templates. Each problem-cell is a five-column sub-grid `(operand-width, auto, operand-width, auto, 1fr)` rendering `lhs op rhs = answer`: fixed-width operand columns aligned right give place-value alignment across rows; the `1fr` answer column makes the writing line stretch to the right edge of the parent column so cells visually fill the page width. `operand-width` is derived from the worksheet-wide `range_` (1.0em for ≤10, 1.5em for ≤100, 2.0em for ≤1000) so columns are only as wide as the digits demand. Local variables inside `problem-cell` use `lhs`/`rhs` (not `left`/`right`) to avoid shadowing Typst alignment keywords.
- **`src/schulaufgaben/cli.py`** — argparse with three subcommands: `generate`, `list`, `describe`. Section specs (`type:k=v,k=v`) are parsed by `parse_section_spec` and dispatched through `build_worksheet`. `--range N` is a worksheet-wide flag (required when any plus/minus section is present); `build_worksheet` injects it into the raw params of those sections and rejects per-spec `range=` with a migration hint. `--mix` collapses all sections into a single synthetic `Section(type="mix", title="Gemischt", ...)` with shuffled problems, leaning on the template's single-section-no-heading rule. `main()` uses `parse_known_args` and emits a quoting hint when section-spec-shaped tokens end up unrecognised (typical cause: shell-split flag values).
- **`scripts/print-batch.sh`** — wrapper around `schulaufgaben generate` and `lp` for printing N sheets to a hardcoded CUPS queue. Not part of the package; the printer name is environment-specific and edited per host. Flags: `--duplex` combines all rendered worksheets via `pdfunite` and submits one duplex (`sides=two-sided-long-edge`) `lp` job — two different worksheets per physical sheet. `-h`/`--help` prints usage. Positional args: `[count] [klasse] [start-seed]` with defaults `5 / 2 / 1`.

The hard rule: **generators own answer correctness; the renderer is a dumb passthrough; the CLI never does math.** Test failures should localise to one layer.

## Testing conventions

- One `tests/test_<generator>.py` per generator. Each suite covers: count exactness, constraint compliance, correctness (re-derive the answer from the prompt and compare), uniqueness, determinism, capacity-overrun errors, parameter validation.
- Tests that shell out to Typst are decorated `@pytest.mark.requires_typst` and auto-skip via `tests/conftest.py` when the binary is missing.
- Generators must raise *in `parse_params`* (before any sampling) for impossible counts. Add a regression test if you encounter a case where this validation is missed.

## Adding a new problem type

1. Create `src/schulaufgaben/generators/<name>.py` implementing the `Generator` protocol; call `register(<Name>Generator())` at module bottom.
2. Add the import to `src/schulaufgaben/generators/__init__.py` so the registry self-populates.
3. Add a German section title to `SECTION_TITLES` in `cli.py`.
4. Write `tests/test_<name>.py` mirroring the existing generator test files.
5. Run `uv run pytest -v` and `uv run basedpyright`.

## What is *not* in scope for v1

Sachaufgaben, units (Geld/Zeit/Längen), geometry, web UI, multi-child progress tracking, YAML presets, plugins, i18n, custom fonts, colour. Adding any of these is a spec discussion. The full list lives in the design spec under "Out-of-scope (YAGNI list)".
