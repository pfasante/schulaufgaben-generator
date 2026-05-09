import random
import re

import pytest

from schulaufgaben.generators.minus import MinusGenerator


def _parse_prompt(prompt: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+) − (\d+)", prompt)
    assert match, f"unexpected prompt format: {prompt!r}"
    return int(match.group(1)), int(match.group(2))


def _has_borrow(a: int, b: int) -> bool:
    while a > 0 or b > 0:
        if (a % 10) < (b % 10):
            return True
        a //= 10
        b //= 10
    return False


def test_minus_count_exact():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "10"})
    assert len(gen.generate(random.Random(42), params)) == 10


def test_minus_non_negative_by_default():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert a >= b
        assert int(p.answer) == a - b


def test_minus_range_respected():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "30"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert 0 <= a <= 100
        assert 0 <= b <= 100


def test_minus_borrow_yes():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "30", "borrow": "yes"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert _has_borrow(a, b), f"{a} - {b} should require borrow"


def test_minus_borrow_no():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "30", "borrow": "no"})
    for p in gen.generate(random.Random(42), params):
        a, b = _parse_prompt(p.prompt)
        assert not _has_borrow(a, b)


def test_minus_negative_results_allowed():
    gen = MinusGenerator()
    params = gen.parse_params(
        {"range": "100", "count": "30", "negative_results": "true"}
    )
    problems = gen.generate(random.Random(42), params)
    for p in problems:
        a, b = _parse_prompt(p.prompt)
        assert int(p.answer) == a - b


def test_minus_uniqueness():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "50"})
    prompts = [p.prompt for p in gen.generate(random.Random(42), params)]
    assert len(set(prompts)) == len(prompts)


def test_minus_determinism():
    gen = MinusGenerator()
    params = gen.parse_params({"range": "100", "count": "30"})
    a = gen.generate(random.Random(42), params)
    b = gen.generate(random.Random(42), params)
    assert a == b


def test_minus_capacity_overrun_raises_in_parse_params():
    gen = MinusGenerator()
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"range": "10", "count": "9999", "borrow": "yes"})


def test_minus_borrow_yes_tight_capacity_caught_in_parse_params():
    # Regression mirror of plus: small ranges with borrow=yes have few valid
    # pairs. parse_params must reject impossible counts before generate runs.
    gen = MinusGenerator()
    with pytest.raises(ValueError, match="exceeds"):
        gen.parse_params({"range": "10", "count": "100", "borrow": "yes"})


def test_minus_rejects_invalid_range():
    gen = MinusGenerator()
    with pytest.raises(ValueError, match="range"):
        gen.parse_params({"range": "50", "count": "5"})


def test_minus_rejects_invalid_borrow():
    gen = MinusGenerator()
    with pytest.raises(ValueError, match="borrow"):
        gen.parse_params({"range": "100", "count": "5", "borrow": "maybe"})


def test_minus_registers_itself_on_import():
    import schulaufgaben.generators.minus  # noqa: F401
    from schulaufgaben.generator import REGISTRY

    assert "minus" in REGISTRY
