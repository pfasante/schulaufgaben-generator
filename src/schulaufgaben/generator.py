import difflib
import random
from typing import Protocol, runtime_checkable

from schulaufgaben.problem import Problem


@runtime_checkable
class Generator(Protocol):
    name: str

    def parse_params(self, raw: dict[str, str]) -> object: ...

    def describe(self) -> str: ...

    def generate(self, rng: random.Random, params: object) -> list[Problem]: ...


REGISTRY: dict[str, Generator] = {}


def register(gen: Generator) -> None:
    if gen.name in REGISTRY:
        raise RuntimeError(f"generator {gen.name!r} already registered")
    REGISTRY[gen.name] = gen


def get(name: str) -> Generator:
    if name in REGISTRY:
        return REGISTRY[name]
    suggestion = _suggest(name)
    msg = f"unknown problem type {name!r}"
    if suggestion:
        msg += f"; did you mean {suggestion!r}?"
    raise KeyError(msg)


def all_names() -> list[str]:
    return sorted(REGISTRY.keys())


def _suggest(name: str) -> str | None:
    matches = difflib.get_close_matches(name, REGISTRY.keys(), n=1, cutoff=0.6)
    return matches[0] if matches else None
