import random
import re

import pytest

from schulaufgaben.generators.plus import PlusGenerator


def _parse_prompt(prompt: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+) \+ (\d+)", prompt)
    assert match, f"unexpected prompt format: {prompt!r}"
    return int(match.group(1)), int(match.group(2))


def _has_carry(a: int, b: int) -> bool:
    while a > 0 or b > 0:
        if (a % 10) + (b % 10) >= 10:
            return True
        a //= 10
        b //= 10
    return False


def test_plus_count_exact():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "10"})
    problems = gen.generate(random.Random(42), params)
    assert len(problems) == 10


def test_plus_range_respected():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert 0 <= a <= 100
        assert 0 <= b <= 100
        assert a + b <= 100


def test_plus_correctness():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "1000", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert int(p.answer) == a + b


def test_plus_carry_yes():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "30", "carry": "yes"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert _has_carry(a, b), f"{a} + {b} should require carry"


def test_plus_carry_no():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "30", "carry": "no"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert not _has_carry(a, b), f"{a} + {b} should not require carry"


def test_plus_uniqueness():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "50"})
    problems = gen.generate(random.Random(42), params)
    prompts = [p.prompt for p in problems]
    assert len(set(prompts)) == len(prompts)


def test_plus_determinism():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "30"})
    a = gen.generate(random.Random(42), params)
    b = gen.generate(random.Random(42), params)
    assert a == b


def test_plus_count_exceeds_capacity_raises_in_parse_params():
    gen = PlusGenerator()
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"range": "10", "count": "9999", "carry": "no"})


def test_plus_carry_yes_tight_capacity_caught_in_parse_params():
    # Regression: range=10 carry=yes has only 9 distinct pairs. parse_params
    # must reject count=10 *before* generate runs, so the user gets a clean
    # validation error rather than a runtime sampling failure.
    gen = PlusGenerator()
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"range": "10", "count": "10", "carry": "yes"})


def test_plus_minimal_range_works():
    gen = PlusGenerator()
    params = gen.parse_params({"range": "10", "count": "5"})
    problems = gen.generate(random.Random(42), params)
    assert len(problems) == 5


def test_plus_rejects_unknown_param():
    gen = PlusGenerator()
    with pytest.raises(ValueError, match="unknown"):
        gen.parse_params({"range": "100", "count": "5", "bogus": "x"})


def test_plus_rejects_invalid_range():
    gen = PlusGenerator()
    with pytest.raises(ValueError, match="range"):
        gen.parse_params({"range": "50", "count": "5"})


def test_plus_rejects_invalid_carry():
    gen = PlusGenerator()
    with pytest.raises(ValueError, match="carry"):
        gen.parse_params({"range": "100", "count": "5", "carry": "maybe"})


def test_plus_registers_itself_on_import():
    import schulaufgaben.generators.plus  # noqa: F401
    from schulaufgaben.generator import REGISTRY

    assert "plus" in REGISTRY
