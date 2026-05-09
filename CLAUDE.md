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
- **`src/schulaufgaben/generators/*.py`** — one file per problem type (`plus`, `minus`, `einmaleins`, `division`). Each is a pure function `(rng, params) -> list[Problem]` and registers itself on import. They never touch I/O or rendering.
- **`src/schulaufgaben/render.py`** — only place that knows about Typst. Serialises `Worksheet` → JSON, copies templates into a tempdir, runs `typst compile` twice (once per output PDF) with `SOURCE_DATE_EPOCH=0` for byte-deterministic output.
- **`src/schulaufgaben/templates/{lib,worksheet,loesungen}.typ`** — package-data Typst templates. Layout helpers in `lib.typ`; the two entry points share data and differ only in per-cell rendering.
- **`src/schulaufgaben/cli.py`** — argparse with three subcommands: `generate`, `list`, `describe`. Section specs (`type:k=v,k=v`) are parsed by `parse_section_spec` and dispatched through `build_worksheet`.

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
