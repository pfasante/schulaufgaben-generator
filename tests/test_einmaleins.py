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
    params = gen.parse_params({"factors": "2-9", "count": "10"})
    assert len(gen.generate(random.Random(42), params)) == 10


def test_einmaleins_correctness():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "20"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert int(p.answer) == a * b


def test_einmaleins_both_factors_in_range():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "2-5", "count": "16"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        # Both factors come from the factors set, not just one.
        assert a in {2, 3, 4, 5}
        assert b in {2, 3, 4, 5}


def test_einmaleins_both_factors_in_list():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "3,7", "count": "4"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert a in {3, 7}
        assert b in {3, 7}


def test_einmaleins_factors_all():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "all", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert 1 <= a <= 10
        assert 1 <= b <= 10


def test_einmaleins_uniqueness():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "40"})
    prompts = [p.prompt for p in gen.generate(random.Random(42), params)]
    assert len(set(prompts)) == len(prompts)


def test_einmaleins_single_factor_only_self_product():
    """With factors='7', both operands must be 7 → only 7·7 is generable."""
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "7", "count": "1"})
    problems = gen.generate(random.Random(42), params)
    assert len(problems) == 1
    a, b = _parse_prompt(problems[0].prompt)
    assert a == 7 and b == 7


def test_einmaleins_determinism():
    gen = EinmaleinsGenerator()
    params = gen.parse_params({"factors": "2-9", "count": "20"})
    a = gen.generate(random.Random(42), params)
    b = gen.generate(random.Random(42), params)
    assert a == b


def test_einmaleins_capacity_overrun_raises():
    gen = EinmaleinsGenerator()
    # factors='3' means 1×1 = 1 distinct problem (only 3·3). count=2 must error.
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"factors": "3", "count": "2"})


def test_einmaleins_capacity_overrun_raises_range():
    gen = EinmaleinsGenerator()
    # factors=2-5 means 4×4 = 16 distinct problems. count=17 must error.
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"factors": "2-5", "count": "17"})


def test_einmaleins_rejects_invalid_factors():
    gen = EinmaleinsGenerator()
    with pytest.raises(ValueError, match="factors"):
        gen.parse_params({"factors": "x-y", "count": "5"})


def test_einmaleins_registers_itself_on_import():
    import schulaufgaben.generators.einmaleins  # noqa: F401
    from schulaufgaben.generator import REGISTRY

    assert "einmaleins" in REGISTRY
