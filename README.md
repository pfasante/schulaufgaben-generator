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
schulaufgaben generate -o klasse2-uebung --seed 42 --klasse 2 --range 100 \
    plus:count=15,carry=mixed \
    minus:count=15,borrow=mixed
```

Produces `klasse2-uebung.pdf` (blank) and `klasse2-uebung-loesungen.pdf` (filled).

### `--range`

`--range N` (one of `10|20|100|1000`) is required when the worksheet contains any
plus or minus section, and it applies to every such section. Per-section
`range=` is no longer accepted — pass it once at the CLI level so the whole
worksheet shares one operand range (and the template can size operand columns
accordingly).

### `--mix`

Pass `--mix` to merge all section problems into a single shuffled list with no
section headings. Useful when you want one combined practice sheet rather than
clearly-labelled sections.

```sh
schulaufgaben generate -o uebung --seed 42 --klasse 2 --range 100 --mix \
    plus:count=15 minus:count=15 \
    einmaleins:factors=2-9,count=15 division:factors=2-9,count=15
```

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
generator's parameters. Quote any flag value that may contain whitespace
(e.g. `-o "$(date +%Y-%m-%d)"`); unquoted shell substitution that produces
multiple words causes the section specs to be misinterpreted.

## Reproducibility

Pass `--seed N` to lock the output. The same seed and the same section specs
produce byte-identical PDFs (verified by the test suite).

## Batch printing

`scripts/print-batch.sh` generates N sheets with sequential seeds and prints
just the worksheets (the Lösungen are discarded) to a CUPS queue.

```sh
scripts/print-batch.sh              # 5 sheets, klasse 2, seeds 1..5
scripts/print-batch.sh 10 3         # 10 sheets, klasse 3, seeds 1..10
scripts/print-batch.sh 5 2 100      # 5 sheets, klasse 2, seeds 100..104
```

The CUPS queue name is hardcoded in the script — edit it for your printer.

## Development

```sh
uv sync --all-extras
uv run pytest             # full test suite (typst-dependent tests auto-skip if absent)
uv run ruff check .
uv run basedpyright
```

The design spec lives at `docs/superpowers/specs/2026-05-09-schulaufgaben-generator-design.md`.
