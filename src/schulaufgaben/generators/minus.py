import random
from dataclasses import dataclass
from typing import Literal

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem

VALID_RANGES = (10, 20, 100, 1000)
BorrowMode = Literal["yes", "no", "mixed"]
KNOWN_PARAMS = frozenset({"range", "count", "borrow", "negative_results"})

# U+2212 MINUS SIGN — typographically correct, distinct from ASCII hyphen.
MINUS_SIGN = "−"


@dataclass(frozen=True)
class MinusParams:
    range_: int
    count: int
    borrow: BorrowMode
    negative_results: bool


class MinusGenerator:
    name = "minus"

    def parse_params(self, raw: dict[str, str]) -> MinusParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for minus: {sorted(unknown)}")
        if "range" not in raw:
            raise ValueError("minus: missing required param 'range'")
        if "count" not in raw:
            raise ValueError("minus: missing required param 'count'")
        try:
            range_ = int(raw["range"])
        except ValueError as e:
            raise ValueError(f"minus: range must be int, got {raw['range']!r}") from e
        if range_ not in VALID_RANGES:
            raise ValueError(f"minus: range must be one of {VALID_RANGES}, got {range_}")
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"minus: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"minus: count must be >= 1, got {count}")
        borrow: BorrowMode = raw.get("borrow", "mixed")  # type: ignore[assignment]
        if borrow not in ("yes", "no", "mixed"):
            raise ValueError(f"minus: borrow must be yes|no|mixed, got {borrow!r}")
        negative_results = _parse_bool(raw.get("negative_results", "false"), "negative_results")
        params = MinusParams(
            range_=range_, count=count, borrow=borrow, negative_results=negative_results
        )
        capacity = _capacity(params)
        if count > capacity:
            raise ValueError(
                f"minus: count={count} exceeds capacity {capacity} "
                f"for range={range_}, borrow={borrow}"
            )
        return params

    def describe(self) -> str:
        return (
            "minus — subtraction\n"
            "  range: 10|20|100|1000     (required)\n"
            "  count: int                (required, >=1)\n"
            "  borrow: yes|no|mixed      (default mixed)\n"
            "  negative_results: bool    (default false; if false, a >= b)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance — see plus.py for rationale.
        assert isinstance(params, MinusParams)
        seen: set[tuple[int, int]] = set()
        problems: list[Problem] = []
        max_attempts = max(1000, 200 * params.count)
        for _ in range(max_attempts):
            if len(problems) >= params.count:
                break
            # Sample both operands uniformly in [0, range] and reject pairs
            # that violate the negative-results constraint. This yields a
            # uniform joint distribution over valid pairs. The previous
            # approach (sampling b in [0, a] when negative_results=false)
            # biased the joint: large-a pairs were over-represented because
            # P(a) was forced uniform regardless of how few valid b's
            # remained.
            a = rng.randint(0, params.range_)
            b = rng.randint(0, params.range_)
            if not params.negative_results and a < b:
                continue
            if (a, b) in seen:
                continue
            if not _borrow_matches(a, b, params.borrow):
                continue
            seen.add((a, b))
            problems.append(
                Problem(
                    prompt=f"{a} {MINUS_SIGN} {b}",
                    answer=str(a - b),
                    metadata={
                        "range": params.range_,
                        "borrow_mode": params.borrow,
                        "actual_borrow": _has_borrow(a, b),
                    },
                )
            )
        if len(problems) < params.count:
            raise ValueError(
                f"minus: could not generate {params.count} unique problems "
                f"under constraints (got {len(problems)})"
            )
        return problems


def _parse_bool(raw: str, name: str) -> bool:
    if raw.lower() in ("true", "yes", "1"):
        return True
    if raw.lower() in ("false", "no", "0"):
        return False
    raise ValueError(f"minus: {name} must be true|false, got {raw!r}")


def _has_borrow(a: int, b: int) -> bool:
    """Return True iff column-wise subtraction of b from a requires borrowing."""
    while a > 0 or b > 0:
        if (a % 10) < (b % 10):
            return True
        a //= 10
        b //= 10
    return False


def _borrow_matches(a: int, b: int, mode: BorrowMode) -> bool:
    if mode == "mixed":
        return True
    has = _has_borrow(a, b)
    return has if mode == "yes" else not has


def _capacity(params: MinusParams) -> int:
    n = params.range_
    if params.borrow == "mixed":
        if params.negative_results:
            return (n + 1) ** 2
        return (n + 1) * (n + 2) // 2  # pairs with a >= b >= 0, a <= n
    return _BORROW_CAPACITY[(n, params.borrow, params.negative_results)]


def _compute_borrow_capacities() -> dict[tuple[int, str, bool], int]:
    out: dict[tuple[int, str, bool], int] = {}
    for r in VALID_RANGES:
        for neg in (False, True):
            yes = no = 0
            if neg:
                pairs = ((a, b) for a in range(r + 1) for b in range(r + 1))
            else:
                pairs = ((a, b) for a in range(r + 1) for b in range(a + 1))
            for a, b in pairs:
                if _has_borrow(a, b):
                    yes += 1
                else:
                    no += 1
            out[(r, "yes", neg)] = yes
            out[(r, "no", neg)] = no
    return out


# Same fail-fast rationale as plus._CARRY_CAPACITY: closed-form heuristics
# overestimate the borrow=yes case for small ranges. Enumerate exactly.
_BORROW_CAPACITY = _compute_borrow_capacities()


register(MinusGenerator())
