import random
import re

import pytest

from schulaufgaben.generators.einmaleins import EinmaleinsGenerator


def _parse_prompt(prompt: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+) · (\d+)", prompt)
    assert match, f"unexpected prompt format: {prompt!r}"
    return int(match.group(1)), int(match.group(2))


def test_einmaleins_count_exact():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "2-9", "count": "10"})
    assert len(gen.generate(random.Random(42), params)) == 10


def test_einmaleins_correctness():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "2-9", "count": "20"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert int(p.answer) == a * b


def test_einmaleins_factor_constraint_range():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "2-5", "count": "20"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        # First factor (the "row") is from {2,3,4,5}; second factor is 1..10
        assert a in {2, 3, 4, 5}
        assert 1 <= b <= 10


def test_einmaleins_factor_constraint_list():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "3,7", "count": "20"})
    rows_seen: set[int] = set()
    for p in gen.generate(random.Random(42), params):
        a, _ = _parse_prompt(p.prompt)
        rows_seen.add(a)
    assert rows_seen <= {3, 7}


def test_einmaleins_rows_all():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "all", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert 1 <= a <= 10
        assert 1 <= b <= 10


def test_einmaleins_uniqueness():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "2-9", "count": "40"})
    prompts = [p.prompt for p in gen.generate(random.Random(42), params)]
    assert len(set(prompts)) == len(prompts)


def test_einmaleins_distinct_orderings():
    """7·8 and 8·7 are distinct prompts (row determines first factor)."""
    gen = EinmaleinsGenerator()
    # Force only row 7; first factor must always be 7
    params = gen.parse_params({"rows": "7", "count": "10"})
    for p in gen.generate(random.Random(42), params):
        a, _ = _parse_prompt(p.prompt)
        assert a == 7


def test_einmaleins_determinism():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"rows": "2-9", "count": "20"})
    a = gen.generate(random.Random(42), params)
    b = gen.generate(random.Random(42), params)
    assert a == b


def test_einmaleins_capacity_overrun_raises():
    gen = EinmaleinsGenerator()
    # rows=3 means 10 distinct problems possible; 11 must error
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"rows": "3", "count": "11"})


def test_einmaleins_rejects_invalid_rows():
    gen = EinmaleinsGenerator()
    with pytest.raises(ValueError, match="rows"):
        gen.parse_params({"rows": "x-y", "count": "5"})


def test_einmaleins_registers_itself_on_import():
    import schulaufgaben.generators.einmaleins  # noqa: F401
    from schulaufgaben.generator import REGISTRY

    assert "einmaleins" in REGISTRY
