import random
from dataclasses import dataclass

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem


KNOWN_PARAMS = frozenset({"divisor", "count", "with_remainder", "result_max"})

DIV_SIGN = ":"


@dataclass(frozen=True)
class DivisionParams:
    divisors: tuple[int, ...]
    count: int
    with_remainder: bool
    result_max: int


class DivisionGenerator:
    name = "division"

    def parse_params(self, raw: dict[str, str]) -> DivisionParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for division: {sorted(unknown)}")
        if "divisor" not in raw:
            raise ValueError("division: missing required param 'divisor'")
        if "count" not in raw:
            raise ValueError("division: missing required param 'count'")
        divisors = _parse_divisor(raw["divisor"])
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"division: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"division: count must be >= 1, got {count}")
        with_remainder = _parse_bool(
            raw.get("with_remainder", "false"), "with_remainder"
        )
        try:
            result_max = int(raw.get("result_max", "10"))
        except ValueError as e:
            raise ValueError(
                f"division: result_max must be int, got {raw.get('result_max')!r}"
            ) from e
        if result_max < 1:
            raise ValueError(f"division: result_max must be >= 1, got {result_max}")
        params = DivisionParams(
            divisors=divisors,
            count=count,
            with_remainder=with_remainder,
            result_max=result_max,
        )
        capacity = _capacity(params)
        if count > capacity:
            raise ValueError(
                f"division: count={count} exceeds capacity {capacity} "
                f"for divisor={raw['divisor']}, result_max={result_max}, "
                f"with_remainder={with_remainder}"
            )
        return params

    def describe(self) -> str:
        return (
            "division — basic division\n"
            "  divisor: range '2-9' | list '2,3' | single '7'  (required, all values >=1)\n"
            "  count: int                                       (required, >=1)\n"
            "  with_remainder: bool                             (default false)\n"
            "  result_max: int                                  (default 10; cap on quotient)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance — see plus.py for rationale.
        assert isinstance(params, DivisionParams)
        all_pairs: list[tuple[int, int, int]] = []  # (divisor, quotient, remainder)
        for d in params.divisors:
            for q in range(1, params.result_max + 1):
                if params.with_remainder:
                    for r in range(0, d):
                        all_pairs.append((d, q, r))
                else:
                    all_pairs.append((d, q, 0))
        rng.shuffle(all_pairs)
        chosen = all_pairs[: params.count]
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


def _parse_divisor(raw: str) -> tuple[int, ...]:
    raw = raw.strip()
    if "-" in raw:
        parts = raw.split("-")
        if len(parts) != 2:
            raise ValueError(f"division: divisor malformed range {raw!r}")
        try:
            start, end = int(parts[0]), int(parts[1])
        except ValueError as e:
            raise ValueError(f"division: divisor range must be ints, got {raw!r}") from e
        if start < 1 or end < start:
            raise ValueError(f"division: divisor must satisfy 1<=start<=end, got {raw!r}")
        return tuple(range(start, end + 1))
    try:
        items = tuple(int(x) for x in raw.split(","))
    except ValueError as e:
        raise ValueError(
            f"division: divisor must be int, range, or comma list, got {raw!r}"
        ) from e
    if not items or any(x < 1 for x in items):
        raise ValueError(f"division: divisor entries must be >=1, got {raw!r}")
    return items


def _capacity(params: DivisionParams) -> int:
    if params.with_remainder:
        return sum(d * params.result_max for d in params.divisors)
    return len(params.divisors) * params.result_max


register(DivisionGenerator())
