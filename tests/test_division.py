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
    params = gen.parse_params({"factors": "2-9", "count": "10"})
    assert len(gen.generate(random.Random(42), params)) == 10


def test_division_clean_when_no_remainder():
    gen = DivisionGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        q, r = _parse_answer(p.answer)
        assert r == 0
        assert a == b * q


def test_division_with_remainder_consistent():
    gen = DivisionGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "30", "with_remainder": "true"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        q, r = _parse_answer(p.answer)
        assert 0 <= r < b
        assert a == b * q + r


def test_division_both_divisor_and_quotient_in_range():
    gen = DivisionGenerator()
    params = gen.parse_params({"factors": "3-5", "count": "9"})
    for p in gen.generate(random.Random(42), params):
        _, b = _parse_prompt(p.prompt)
        q, _ = _parse_answer(p.answer)
        # The constraint applies to BOTH the divisor (b in prompt) and the
        # quotient (q in answer), mirroring einmaleins where both factors are
        # in the same set.
        assert b in {3, 4, 5}
        assert q in {3, 4, 5}


def test_division_both_in_list():
    gen = DivisionGenerator()
    params = gen.parse_params({"factors": "3,7", "count": "4"})
    for p in gen.generate(random.Random(42), params):
        _, b = _parse_prompt(p.prompt)
        q, _ = _parse_answer(p.answer)
        assert b in {3, 7}
        assert q in {3, 7}


def test_division_uniqueness():
    gen = DivisionGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "40"})
    prompts = [p.prompt for p in gen.generate(random.Random(42), params)]
    assert len(set(prompts)) == len(prompts)


def test_division_determinism():
    gen = DivisionGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "20"})
    a = gen.generate(random.Random(42), params)
    b = gen.generate(random.Random(42), params)
    assert a == b


def test_division_capacity_overrun_raises_no_remainder():
    gen = DivisionGenerator()
    # factors='2' means 1×1 = 1 distinct problem (2:2 only). count=2 must error.
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"factors": "2", "count": "2"})


def test_division_capacity_overrun_raises_range_no_remainder():
    gen = DivisionGenerator()
    # factors=2-5 means 4×4 = 16 distinct problems. count=17 must error.
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"factors": "2-5", "count": "17"})


def test_division_capacity_with_remainder_is_larger():
    gen = DivisionGenerator()
    # factors=2-3 with remainder: each (d, q) gives d remainder choices.
    # capacity = len(factors) * sum(factors) = 2 * 5 = 10
    params = gen.parse_params({"factors": "2-3", "count": "10", "with_remainder": "true"})
    assert len(gen.generate(random.Random(42), params)) == 10
    # count=11 must error
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"factors": "2-3", "count": "11", "with_remainder": "true"})


def test_division_rejects_invalid_factors():
    gen = DivisionGenerator()
    with pytest.raises(ValueError, match="factors"):
        gen.parse_params({"factors": "0-9", "count": "5"})


def test_division_rejects_result_max_param():
    # result_max is no longer a parameter (max quotient = max(factors)).
    gen = DivisionGenerator()
    with pytest.raises(ValueError, match="unknown"):
        gen.parse_params({"factors": "2-9", "count": "5", "result_max": "10"})


def test_division_registers_itself_on_import():
    import schulaufgaben.generators.division  # noqa: F401
    from schulaufgaben.generator import REGISTRY

    assert "division" in REGISTRY
