import random
import re

import pytest

from schulaufgaben.generators.division import DivisionGenerator


def _parse_prompt(prompt: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+) : (\d+)", prompt)
    assert match, f"unexpected prompt format: {prompt!r}"
    return int(match.group(1)), int(match.group(2))


def _parse_answer(answer: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)(?: R (\d+))?", answer)
    assert match, f"unexpected answer format: {answer!r}"
    quotient = int(match.group(1))
    remainder = int(match.group(2)) if match.group(2) is not None else 0
    return quotient, remainder


def test_division_count_exact():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "2-9", "count": "10"})
    assert len(gen.generate(random.Random(42), params)) == 10


def test_division_clean_when_no_remainder():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "2-9", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        q, r = _parse_answer(p.answer)
        assert r == 0
        assert a == b * q


def test_division_with_remainder_consistent():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "2-9", "count": "30", "with_remainder": "true"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        q, r = _parse_answer(p.answer)
        assert 0 <= r < b
        assert a == b * q + r


def test_division_divisor_in_range():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "3-5", "count": "20"})
    for p in gen.generate(random.Random(42), params):
        _, b = _parse_prompt(p.prompt)
        assert b in {3, 4, 5}


def test_division_quotient_bounded_by_result_max():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "2-9", "count": "20", "result_max": "5"})
    for p in gen.generate(random.Random(42), params):
        q, _ = _parse_answer(p.answer)
        assert 1 <= q <= 5


def test_division_uniqueness():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "2-9", "count": "40"})
    prompts = [p.prompt for p in gen.generate(random.Random(42), params)]
    assert len(set(prompts)) == len(prompts)


def test_division_determinism():
    gen = DivisionGenerator()
    params = gen.parse_params({"divisor": "2-9", "count": "20"})
    a = gen.generate(random.Random(42), params)
    b = gen.generate(random.Random(42), params)
    assert a == b


def test_division_capacity_overrun_raises():
    gen = DivisionGenerator()
    # Only divisor 2, result_max 3, no remainder → 3 problems max.
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"divisor": "2", "count": "10", "result_max": "3"})


def test_division_rejects_invalid_divisor():
    gen = DivisionGenerator()
    with pytest.raises(ValueError, match="divisor"):
        gen.parse_params({"divisor": "0-9", "count": "5"})


def test_division_registers_itself_on_import():
    import schulaufgaben.generators.division  # noqa: F401
    from schulaufgaben.generator import REGISTRY

    assert "division" in REGISTRY
