import random
from dataclasses import dataclass

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem


KNOWN_PARAMS = frozenset({"rows", "count"})

# U+00B7 MIDDLE DOT — German Grundschule multiplication symbol.
MULT_SIGN = "·"


@dataclass(frozen=True)
class EinmaleinsParams:
    rows: tuple[int, ...]   # which "row" of the multiplication table to draw the first factor from
    count: int


class EinmaleinsGenerator:
    name = "einmaleins"

    def parse_params(self, raw: dict[str, str]) -> EinmaleinsParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for einmaleins: {sorted(unknown)}")
        if "rows" not in raw:
            raise ValueError("einmaleins: missing required param 'rows'")
        if "count" not in raw:
            raise ValueError("einmaleins: missing required param 'count'")
        rows = _parse_rows(raw["rows"])
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"einmaleins: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"einmaleins: count must be >= 1, got {count}")
        capacity = len(rows) * 10  # second factor is 1..10
        if count > capacity:
            raise ValueError(
                f"einmaleins: count={count} exceeds capacity {capacity} for rows={raw['rows']}"
            )
        return EinmaleinsParams(rows=rows, count=count)

    def describe(self) -> str:
        return (
            "einmaleins — multiplication tables (1..10 × rows)\n"
            "  rows: range like '2-9' | list like '2,3,7' | 'all'  (required)\n"
            "  count: int                                          (required, >=1)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance — see plus.py for rationale.
        assert isinstance(params, EinmaleinsParams)
        all_pairs = [(r, j) for r in params.rows for j in range(1, 11)]
        rng.shuffle(all_pairs)
        chosen = all_pairs[: params.count]
        return [
            Problem(
                prompt=f"{a} {MULT_SIGN} {b}",
                answer=str(a * b),
                metadata={"row": a, "factor": b},
            )
            for a, b in chosen
        ]


def _parse_rows(raw: str) -> tuple[int, ...]:
    raw = raw.strip()
    if raw == "all":
        return tuple(range(1, 11))
    if "-" in raw:
        parts = raw.split("-")
        if len(parts) != 2:
            raise ValueError(f"einmaleins: rows malformed range {raw!r}")
        try:
            start, end = int(parts[0]), int(parts[1])
        except ValueError as e:
            raise ValueError(f"einmaleins: rows range must be ints, got {raw!r}") from e
        if not (1 <= start <= end <= 10):
            raise ValueError(f"einmaleins: rows must satisfy 1<=start<=end<=10, got {raw!r}")
        return tuple(range(start, end + 1))
    try:
        items = tuple(int(x) for x in raw.split(","))
    except ValueError as e:
        raise ValueError(f"einmaleins: rows list must be comma-separated ints, got {raw!r}") from e
    if not items:
        raise ValueError("einmaleins: rows list is empty")
    if not all(1 <= x <= 10 for x in items):
        raise ValueError(f"einmaleins: rows entries must be 1..10, got {raw!r}")
    return items


register(EinmaleinsGenerator())
