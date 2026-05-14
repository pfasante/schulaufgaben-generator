import argparse
import random
import re
import sys

import schulaufgaben.generators  # noqa: F401 — populates the registry
from schulaufgaben.generator import all_names, get
from schulaufgaben.problem import Section, Worksheet
from schulaufgaben.render import RendererError, render

SECTION_TITLES = {
    "plus": "Plus",
    "minus": "Minus",
    "einmaleins": "Einmaleins",
    "division": "Geteilt",
}

# Generator types that consume the worksheet-wide --range value via injection
# rather than accepting a per-spec range= parameter.
_RANGE_AWARE_TYPES = frozenset({"plus", "minus"})

# Valid values for --range (must match plus.VALID_RANGES / minus.VALID_RANGES).
VALID_RANGES = (10, 20, 100, 1000)

# Section specs always start with a generator-name-shaped token (lowercase
# letters, underscores, or hyphens) followed by ':'. This is distinctive enough
# to discriminate from typical typos or shell-split values like timestamps
# ('00:42:30') or URLs ('URL:...'). Used to recognise specs that argparse
# rejected as 'unrecognized' so we can emit a more helpful diagnostic.
_SECTION_SPEC_PATTERN = re.compile(r"^[a-z][a-z_-]*:")


class SectionSpecError(ValueError):
    """Raised when a section spec like `type:k=v,k=v` is malformed."""


def parse_section_spec(spec: str) -> tuple[str, dict[str, str]]:
    """Parse a single positional section spec into (type, params)."""
    if ":" not in spec:
        raise SectionSpecError(f"section spec missing ':' (got {spec!r})")
    type_, _, body = spec.partition(":")
    if not type_:
        raise SectionSpecError(f"section spec has empty type (got {spec!r})")
    params: dict[str, str] = {}
    if body:
        for kv in body.split(","):
            if "=" not in kv:
                raise SectionSpecError(f"section {type_!r}: expected k=v, got {kv!r}")
            k, _, v = kv.partition("=")
            if not k:
                raise SectionSpecError(f"section {type_!r}: empty key in {kv!r}")
            if k in params:
                raise SectionSpecError(f"section {type_!r}: duplicate key {k!r}")
            params[k] = v
    return type_, params


def build_worksheet(
    seed: int,
    klasse: int | None,
    title: str | None,
    section_specs: list[str],
    mix: bool = False,
    range_: int | None = None,
) -> Worksheet:
    rng = random.Random(seed)
    sections: list[Section] = []
    for raw in section_specs:
        type_, raw_params = parse_section_spec(raw)
        if type_ in _RANGE_AWARE_TYPES:
            if "range" in raw_params:
                raise SectionSpecError(
                    f"section {type_!r}: 'range' is no longer accepted in section "
                    "specs; pass it once via --range N (applies to all plus/minus "
                    "sections in this worksheet)"
                )
            if range_ is None:
                raise SectionSpecError(
                    f"section {type_!r}: plus/minus sections require --range N at "
                    f"the CLI level (choices: {list(VALID_RANGES)})"
                )
            raw_params = {"range": str(range_), **raw_params}
        gen = get(type_)
        params = gen.parse_params(raw_params)
        problems = gen.generate(rng, params)
        sections.append(
            Section(
                type=type_,
                title=SECTION_TITLES.get(type_, type_),
                problems=problems,
            )
        )
    if mix and len(sections) > 1:
        all_problems = [p for s in sections for p in s.problems]
        rng.shuffle(all_problems)
        sections = [Section(type="mix", title="Gemischt", problems=all_problems)]
    if title is None:
        title = " · ".join(s.title or s.type for s in sections)
    return Worksheet(
        title=title,
        klasse=klasse,
        sections=sections,
        seed=seed,
        range_=range_,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="schulaufgaben",
        description="Generate Grundschule arithmetic worksheets as paired PDFs.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    gen_p = sub.add_parser("generate", help="generate worksheet PDFs")
    gen_p.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="NAME",
        help="output basename (default: schulaufgaben-<seed>)",
    )
    gen_p.add_argument(
        "--seed",
        type=int,
        default=None,
        help="random seed (default: a random 31-bit int)",
    )
    gen_p.add_argument(
        "--klasse",
        type=int,
        default=None,
        choices=(1, 2, 3, 4),
        help="grade level 1..4 (controls font size and column count)",
    )
    gen_p.add_argument("--title", default=None, help="optional sheet title")
    gen_p.add_argument(
        "--range",
        dest="range_",
        type=int,
        default=None,
        choices=VALID_RANGES,
        help=(
            "operand range for plus/minus problems (one of 10|20|100|1000). "
            "Applies to every plus/minus section in the worksheet; section "
            "specs must not contain their own range= value."
        ),
    )
    gen_p.add_argument(
        "--mix",
        action="store_true",
        help=(
            "merge all sections into a single shuffled section; suppresses "
            "section headings on the rendered sheet"
        ),
    )
    gen_p.add_argument(
        "sections",
        nargs="*",
        metavar="SECTION",
        help="one or more section specs: type:k=v,k=v",
    )

    sub.add_parser("list", help="list registered problem types")

    desc_p = sub.add_parser("describe", help="show parameter schema for a problem type")
    desc_p.add_argument("type", help="problem type name")

    return parser


def _cmd_list() -> int:
    for name in all_names():
        print(name)
    return 0


def _cmd_describe(type_: str) -> int:
    try:
        gen = get(type_)
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(gen.describe())
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    if not args.sections:
        print("error: generate requires at least one section spec", file=sys.stderr)
        return 2
    seed = args.seed if args.seed is not None else random.randint(0, 2**31 - 1)
    output_basename = args.output if args.output is not None else f"schulaufgaben-{seed}"
    try:
        worksheet = build_worksheet(
            seed=seed,
            klasse=args.klasse,
            title=args.title,
            section_specs=args.sections,
            mix=args.mix,
            range_=args.range_,
        )
    except (SectionSpecError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    try:
        worksheet_pdf, loesungen_pdf = render(worksheet, output_basename)
    except RendererError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"wrote {worksheet_pdf}")
    print(f"wrote {loesungen_pdf}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args, unknown = parser.parse_known_args(argv)
    if unknown:
        lost = [a for a in unknown if _SECTION_SPEC_PATTERN.match(a)]
        if lost:
            other = [a for a in unknown if a not in lost]
            print(
                "error: section specs lost during argument parsing: "
                + ", ".join(repr(a) for a in lost),
                file=sys.stderr,
            )
            if other:
                print(f"  also unrecognized: {' '.join(other)}", file=sys.stderr)
            print(
                "hint: this usually means a flag value (e.g. -o or --title) "
                "contained whitespace that the shell split into multiple tokens.",
                file=sys.stderr,
            )
            print(
                '  Quote the value, e.g.  -o "name with spaces"  or  -o "$(date +%Y-%m-%d)"',
                file=sys.stderr,
            )
            return 2
        parser.error(f"unrecognized arguments: {' '.join(unknown)}")
    if args.cmd == "list":
        return _cmd_list()
    if args.cmd == "describe":
        return _cmd_describe(args.type)
    if args.cmd == "generate":
        return _cmd_generate(args)
    parser.error(f"unknown command {args.cmd!r}")
    return 2  # unreachable; argparse exits
