# schulaufgaben-generator

Stateless CLI that produces paired PDFs of German Grundschule (Klasse 1–4) arithmetic
practice sheets — one blank worksheet, one Lösungen answer key.

## Install

Requires Python 3.12+ and the [Typst](https://typst.app/) binary on your PATH.

```sh
# Clone, then:
uv tool install .
typst --version    # confirm typst is available
```

## Usage

```sh
schulaufgaben generate -o klasse2-uebung --seed 42 --klasse 2 \
    plus:range=100,count=15,carry=mixed \
    minus:range=100,count=15,borrow=mixed
```

Produces `klasse2-uebung.pdf` (blank) and `klasse2-uebung-loesungen.pdf` (filled).

### Other subcommands

```sh
schulaufgaben list                 # list registered problem types
schulaufgaben describe einmaleins  # show parameters for a problem type
```

### Section spec grammar

Each positional argument to `generate` is one section in the format:

```
<type>:<k>=<v>[,<k>=<v>...]
```

No spaces inside a section spec. See `schulaufgaben describe <type>` for each
generator's parameters.

## Reproducibility

Pass `--seed N` to lock the output. The same seed and the same section specs
produce byte-identical PDFs (verified by the test suite).

## Development

```sh
uv sync --all-extras
uv run pytest             # full test suite (typst-dependent tests auto-skip if absent)
uv run ruff check .
uv run basedpyright
```

The design spec lives at `docs/superpowers/specs/2026-05-09-schulaufgaben-generator-design.md`.
