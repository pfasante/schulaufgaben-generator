import random

import pytest

from schulaufgaben.generator import REGISTRY, all_names, get, register
from schulaufgaben.problem import Problem


class _Dummy:
    name = "dummy"

    def parse_params(self, raw: dict[str, str]) -> dict[str, str]:
        return dict(raw)

    def describe(self) -> str:
        return "dummy generator for tests"

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        return []


@pytest.fixture(autouse=True)
def _isolated_registry():
    """Save, clear, restore the registry around each test.

    We mutate the dict in place rather than rebinding the module attribute,
    so the `from ... import REGISTRY` at the top of this file keeps pointing
    to the dict we're modifying.
    """
    saved = dict(REGISTRY)
    REGISTRY.clear()
    yield
    REGISTRY.clear()
    REGISTRY.update(saved)


def test_register_adds_to_registry():
    register(_Dummy())
    assert "dummy" in REGISTRY


def test_register_rejects_duplicates():
    register(_Dummy())
    with pytest.raises(RuntimeError, match="already registered"):
        register(_Dummy())


def test_get_returns_registered_generator():
    d = _Dummy()
    register(d)
    assert get("dummy") is d


def test_get_unknown_raises_with_suggestion():
    register(_Dummy())
    with pytest.raises(KeyError, match="unknown problem type 'dumy'"):
        get("dumy")


def test_all_names_returns_sorted_keys():
    register(_Dummy())
    assert all_names() == ["dummy"]
