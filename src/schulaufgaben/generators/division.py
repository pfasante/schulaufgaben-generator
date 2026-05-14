import random
from dataclasses import dataclass

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem

KNOWN_PARAMS = frozenset({"factors", "count", "with_remainder"})

DIV_SIGN = ":"


@dataclass(frozen=True)
class DivisionParams:
    # The set from which both the divisor and the quotient are drawn. The
    # dividend is computed as divisor * quotient (+ remainder), mirroring how
    # the einmaleins generator draws both factors from a shared set.
    factors: tuple[int, ...]
    count: int
    with_remainder: bool


class DivisionGenerator:
    name = "division"

    def parse_params(self, raw: dict[str, str]) -> DivisionParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for division: {sorted(unknown)}")
        if "factors" not in raw:
            raise ValueError("division: missing required param 'factors'")
        if "count" not in raw:
            raise ValueError("division: missing required param 'count'")
        factors = _parse_factors(raw["factors"])
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"division: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"division: count must be >= 1, got {count}")
        with_remainder = _parse_bool(raw.get("with_remainder", "false"), "with_remainder")
        params = DivisionParams(
            factors=factors,
            count=count,
            with_remainder=with_remainder,
        )
        capacity = _capacity(params)
        if count > capacity:
            raise ValueError(
                f"division: count={count} exceeds capacity {capacity} "
                f"for factors={raw['factors']}, with_remainder={with_remainder}"
            )
        return params

    def describe(self) -> str:
        return (
            "division — basic division (both divisor and quotient drawn from the same set)\n"
            "  factors: range '2-9' | list '2,3' | single '7'  (required, all values >=1)\n"
            "  count: int                                       (required, >=1)\n"
            "  with_remainder: bool                             (default false)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance — see plus.py for rationale.
        assert isinstance(params, DivisionParams)
        all_triples: list[tuple[int, int, int]] = []  # (divisor, quotient, remainder)
        for d in params.factors:
            for q in params.factors:
                if params.with_remainder:
                    for r in range(0, d):
                        all_triples.append((d, q, r))
                else:
                    all_triples.append((d, q, 0))
        rng.shuffle(all_triples)
        chosen = all_triples[: params.count]
        problems: list[Problem] = []
        for d, q, r in chosen:
            dividend = d * q + r
            answer = f"{q}" if r == 0 else f"{q} R {r}"
            problems.append(
                Problem(
                    prompt=f"{dividend} {DIV_SIGN} {d}",
                    answer=answer,
                    metadata={
                        "divisor": d,
                        "quotient": q,
                        "remainder": r,
                        "with_remainder": params.with_remainder,
                    },
                )
            )
        return problems


def _parse_bool(raw: str, name: str) -> bool:
    if raw.lower() in ("true", "yes", "1"):
        return True
    if raw.lower() in ("false", "no", "0"):
        return False
    raise ValueError(f"division: {name} must be true|false, got {raw!r}")


def _parse_factors(raw: str) -> tuple[int, ...]:
    raw = raw.strip()
    if "-" in raw:
        parts = raw.split("-")
        if len(parts) != 2:
            raise ValueError(f"division: factors malformed range {raw!r}")
        try:
            start, end = int(parts[0]), int(parts[1])
        except ValueError as e:
            raise ValueError(f"division: factors range must be ints, got {raw!r}") from e
        if start < 1 or end < start:
            raise ValueError(f"division: factors must satisfy 1<=start<=end, got {raw!r}")
        return tuple(range(start, end + 1))
    try:
        items = tuple(int(x) for x in raw.split(","))
    except ValueError as e:
        raise ValueError(f"division: factors must be int, range, or comma list, got {raw!r}") from e
    if not items or any(x < 1 for x in items):
        raise ValueError(f"division: factors entries must be >=1, got {raw!r}")
    return items


def _capacity(params: DivisionParams) -> int:
    if params.with_remainder:
        # Each (divisor d, quotient q) gives d possible remainders r ∈ [0, d-1].
        return len(params.factors) * sum(params.factors)
    return len(params.factors) ** 2


register(DivisionGenerator())
