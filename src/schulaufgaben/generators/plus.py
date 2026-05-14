import random
from dataclasses import dataclass
from typing import Literal

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem

VALID_RANGES = (10, 20, 100, 1000)
CarryMode = Literal["yes", "no", "mixed"]
KNOWN_PARAMS = frozenset({"range", "count", "carry"})


@dataclass(frozen=True)
class PlusParams:
    range_: int
    count: int
    carry: CarryMode


class PlusGenerator:
    name = "plus"

    def parse_params(self, raw: dict[str, str]) -> PlusParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for plus: {sorted(unknown)}")
        if "range" not in raw:
            raise ValueError("plus: missing required param 'range'")
        if "count" not in raw:
            raise ValueError("plus: missing required param 'count'")
        try:
            range_ = int(raw["range"])
        except ValueError as e:
            raise ValueError(f"plus: range must be int, got {raw['range']!r}") from e
        if range_ not in VALID_RANGES:
            raise ValueError(f"plus: range must be one of {VALID_RANGES}, got {range_}")
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"plus: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"plus: count must be >= 1, got {count}")
        carry: CarryMode = raw.get("carry", "mixed")  # type: ignore[assignment]
        if carry not in ("yes", "no", "mixed"):
            raise ValueError(f"plus: carry must be yes|no|mixed, got {carry!r}")
        params = PlusParams(range_=range_, count=count, carry=carry)
        capacity = _capacity(params)
        if count > capacity:
            raise ValueError(
                f"plus: count={count} exceeds capacity {capacity} for range={range_}, carry={carry}"
            )
        return params

    def describe(self) -> str:
        return (
            "plus — addition\n"
            "  range: 10|20|100|1000  (required)\n"
            "  count: int             (required, >=1)\n"
            "  carry: yes|no|mixed    (default mixed)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        assert isinstance(params, PlusParams)
        seen: set[tuple[int, int]] = set()
        problems: list[Problem] = []
        max_attempts = max(1000, 200 * params.count)
        for _ in range(max_attempts):
            if len(problems) >= params.count:
                break
            # Sample both operands uniformly in [0, range] and reject pairs
            # that violate a + b <= range. This yields a uniform distribution
            # over the triangle of valid pairs. The previous approach
            # (sampling b in [0, range - a] after a) biased the joint:
            # large-a / small-b pairs were over-represented because P(a) was
            # forced uniform regardless of how few valid b's remained.
            a = rng.randint(0, params.range_)
            b = rng.randint(0, params.range_)
            if a + b > params.range_:
                continue
            if (a, b) in seen:
                continue
            if not _carry_matches(a, b, params.carry):
                continue
            seen.add((a, b))
            problems.append(
                Problem(
                    prompt=f"{a} + {b}",
                    answer=str(a + b),
                    metadata={
                        "range": params.range_,
                        "carry_mode": params.carry,
                        "actual_carry": _has_carry(a, b),
                    },
                )
            )
        if len(problems) < params.count:
            raise ValueError(
                f"plus: could not generate {params.count} unique problems "
                f"under constraints (got {len(problems)})"
            )
        return problems


def _has_carry(a: int, b: int) -> bool:
    while a > 0 or b > 0:
        if (a % 10) + (b % 10) >= 10:
            return True
        a //= 10
        b //= 10
    return False


def _carry_matches(a: int, b: int, mode: CarryMode) -> bool:
    if mode == "mixed":
        return True
    has = _has_carry(a, b)
    return has if mode == "yes" else not has


def _capacity(params: PlusParams) -> int:
    n = params.range_
    if params.carry == "mixed":
        return (n + 1) * (n + 2) // 2  # pairs (a, b) with a, b >= 0 and a+b <= n
    return _CARRY_CAPACITY[(n, params.carry)]


def _compute_carry_capacities() -> dict[tuple[int, str], int]:
    out: dict[tuple[int, str], int] = {}
    for r in VALID_RANGES:
        yes = no = 0
        for a in range(r + 1):
            for b in range(r + 1 - a):
                if _has_carry(a, b):
                    yes += 1
                else:
                    no += 1
        out[(r, "yes")] = yes
        out[(r, "no")] = no
    return out


# Exact pair counts per (range, carry) — precomputed once at import.
# The closed-form heuristic `total // 2` overestimates carry=yes for small ranges
# (range=10 has 9 carry pairs, not 33), letting parse_params silently accept counts
# that generate would then fail on. Enumeration is cheap and correct.
_CARRY_CAPACITY = _compute_carry_capacities()


register(PlusGenerator())
