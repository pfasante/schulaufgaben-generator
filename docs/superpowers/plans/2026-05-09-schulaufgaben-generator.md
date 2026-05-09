# Schulaufgaben-Generator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a stateless CLI (`schulaufgaben`) that produces paired worksheet/Lösungen PDFs of Grundschule (Klasse 1–4) arithmetic, driven by `type:k=v,k=v` section specs.

**Architecture:** Three hard seams — argparse CLI → pure-function generator registry → Python renderer that shells out to Typst with a JSON data file. Spec lives at `docs/superpowers/specs/2026-05-09-schulaufgaben-generator-design.md`.

**Tech Stack:** Python 3.12+ (stdlib-only runtime), Typst (external binary), pytest, ruff, basedpyright. Managed by `uv`.

---

## Task 1: Project scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `src/schulaufgaben/__init__.py`
- Create: `src/schulaufgaben/__main__.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write `pyproject.toml`**

```toml
[project]
name = "schulaufgaben-generator"
version = "0.1.0"
description = "Generates Grundschule (Klasse 1-4) arithmetic worksheets as paired PDFs"
requires-python = ">=3.12"
dependencies = []

[project.scripts]
schulaufgaben = "schulaufgaben.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/schulaufgaben"]

[tool.hatch.build.targets.wheel.force-include]
"src/schulaufgaben/templates" = "schulaufgaben/templates"

[dependency-groups]
dev = [
    "pytest>=8",
    "ruff>=0.6",
    "basedpyright>=1.13",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "requires_typst: skipped automatically when the `typst` binary is not on PATH",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM"]

[tool.basedpyright]
include = ["src", "tests"]
pythonVersion = "3.12"
typeCheckingMode = "standard"
```

- [ ] **Step 2: Write `.gitignore`**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.ruff_cache/
.basedpyright/

# uv / venv
.venv/
uv.lock

# Build artefacts
dist/
build/

# Generated PDFs (avoid committing personal worksheets)
*.pdf
!docs/**/*.pdf
```

- [ ] **Step 3: Write `src/schulaufgaben/__init__.py`**

```python
"""Schulaufgaben-Generator: Grundschule arithmetic worksheets as PDFs."""

__version__ = "0.1.0"
```

- [ ] **Step 4: Write `src/schulaufgaben/__main__.py`**

```python
from schulaufgaben.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 5: Write `tests/__init__.py`**

```python
```

(Empty file — marks `tests/` as a package so pytest collection is unambiguous.)

- [ ] **Step 6: Write `tests/conftest.py`**

```python
import shutil

import pytest


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if shutil.which("typst") is not None:
        return
    skip_marker = pytest.mark.skip(reason="typst binary not on PATH")
    for item in items:
        if "requires_typst" in item.keywords:
            item.add_marker(skip_marker)
```

- [ ] **Step 7: Bootstrap the venv and confirm pytest collects**

Run: `uv sync --all-extras`
Then: `uv run pytest --collect-only`
Expected: zero tests collected, zero errors. If pytest reports an import error, fix the offending file before continuing.

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml .gitignore src/schulaufgaben/__init__.py src/schulaufgaben/__main__.py tests/__init__.py tests/conftest.py
git commit -m "Add project scaffolding (pyproject, package skeleton, pytest config)"
```

---

## Task 2: Core data model

**Files:**
- Create: `src/schulaufgaben/problem.py`
- Create: `tests/test_problem.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_problem.py
from dataclasses import FrozenInstanceError

import pytest

from schulaufgaben.problem import Problem, Section, Worksheet


def test_problem_is_frozen():
    p = Problem(prompt="3 + 4", answer="7", metadata={"range": 10})
    with pytest.raises(FrozenInstanceError):
        p.prompt = "1 + 1"  # type: ignore[misc]


def test_problem_equality_by_value():
    a = Problem(prompt="3 + 4", answer="7", metadata={"range": 10})
    b = Problem(prompt="3 + 4", answer="7", metadata={"range": 10})
    assert a == b


def test_section_holds_problems():
    p = Problem(prompt="3 + 4", answer="7", metadata={})
    s = Section(type="plus", title="Plus", problems=[p])
    assert s.type == "plus"
    assert s.title == "Plus"
    assert len(s.problems) == 1


def test_worksheet_round_trips_through_serialisation():
    p = Problem(prompt="3 + 4", answer="7", metadata={"range": 10})
    s = Section(type="plus", title="Plus", problems=[p])
    w = Worksheet(title="Klasse 2 — Test", klasse=2, sections=[s], seed=42)
    assert w.title == "Klasse 2 — Test"
    assert w.klasse == 2
    assert w.seed == 42
    assert w.sections[0].problems[0].answer == "7"
```

- [ ] **Step 2: Run the test, confirm it fails**

Run: `uv run pytest tests/test_problem.py -v`
Expected: `ModuleNotFoundError: No module named 'schulaufgaben.problem'`.

- [ ] **Step 3: Implement the data model**

```python
# src/schulaufgaben/problem.py
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Problem:
    prompt: str
    answer: str
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class Section:
    type: str
    title: str | None
    problems: list[Problem]


@dataclass(frozen=True)
class Worksheet:
    title: str
    klasse: int | None
    sections: list[Section]
    seed: int
```

- [ ] **Step 4: Run the test, confirm it passes**

Run: `uv run pytest tests/test_problem.py -v`
Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add src/schulaufgaben/problem.py tests/test_problem.py
git commit -m "Add Problem, Section, Worksheet dataclasses"
```

---

## Task 3: Generator protocol + registry

**Files:**
- Create: `src/schulaufgaben/generator.py`
- Create: `src/schulaufgaben/generators/__init__.py`
- Create: `tests/test_generator.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_generator.py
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
```

- [ ] **Step 2: Run the test, confirm it fails**

Run: `uv run pytest tests/test_generator.py -v`
Expected: `ModuleNotFoundError: No module named 'schulaufgaben.generator'`.

- [ ] **Step 3: Implement `src/schulaufgaben/generator.py`**

```python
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
```

- [ ] **Step 4: Implement empty `src/schulaufgaben/generators/__init__.py`**

```python
"""Generator modules — each registers itself on import."""
```

(Generator imports get added in Tasks 4–7. Keep the docstring; lint/type tooling treats it as a real module.)

- [ ] **Step 5: Run the test, confirm it passes**

Run: `uv run pytest tests/test_generator.py -v`
Expected: 5 passed.

- [ ] **Step 6: Commit**

```bash
git add src/schulaufgaben/generator.py src/schulaufgaben/generators/__init__.py tests/test_generator.py
git commit -m "Add Generator protocol and module-level registry"
```

---

## Task 4: `plus` generator

**Files:**
- Create: `src/schulaufgaben/generators/plus.py`
- Modify: `src/schulaufgaben/generators/__init__.py`
- Create: `tests/test_plus.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_plus.py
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
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_plus.py -v`
Expected: `ModuleNotFoundError: No module named 'schulaufgaben.generators.plus'`.

- [ ] **Step 3: Implement `src/schulaufgaben/generators/plus.py`**

```python
import random
from dataclasses import dataclass
from typing import Literal

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem


VALID_RANGES = (10, 20, 100, 1000)
CarryMode = Literal["yes", "no", "mixed"]
KNOWN_PARAMS = frozenset({"range", "count", "carry"})


@dataclass(frozen=True)
class PlusParams:
    range_: int
    count: int
    carry: CarryMode


class PlusGenerator:
    name = "plus"

    def parse_params(self, raw: dict[str, str]) -> PlusParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for plus: {sorted(unknown)}")
        if "range" not in raw:
            raise ValueError("plus: missing required param 'range'")
        if "count" not in raw:
            raise ValueError("plus: missing required param 'count'")
        try:
            range_ = int(raw["range"])
        except ValueError as e:
            raise ValueError(f"plus: range must be int, got {raw['range']!r}") from e
        if range_ not in VALID_RANGES:
            raise ValueError(f"plus: range must be one of {VALID_RANGES}, got {range_}")
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"plus: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"plus: count must be >= 1, got {count}")
        carry: CarryMode = raw.get("carry", "mixed")  # type: ignore[assignment]
        if carry not in ("yes", "no", "mixed"):
            raise ValueError(f"plus: carry must be yes|no|mixed, got {carry!r}")
        params = PlusParams(range_=range_, count=count, carry=carry)
        capacity = _capacity(params)
        if count > capacity:
            raise ValueError(
                f"plus: count={count} exceeds capacity {capacity} "
                f"for range={range_}, carry={carry}"
            )
        return params

    def describe(self) -> str:
        return (
            "plus — addition\n"
            "  range: 10|20|100|1000  (required)\n"
            "  count: int             (required, >=1)\n"
            "  carry: yes|no|mixed    (default mixed)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance: Generator.generate accepts `params: object`,
        # so concrete generators must too. We narrow at the boundary.
        assert isinstance(params, PlusParams)
        seen: set[tuple[int, int]] = set()
        problems: list[Problem] = []
        max_attempts = max(1000, 200 * params.count)
        for _ in range(max_attempts):
            if len(problems) >= params.count:
                break
            a = rng.randint(0, params.range_)
            b = rng.randint(0, params.range_ - a)
            if (a, b) in seen:
                continue
            if not _carry_matches(a, b, params.carry):
                continue
            seen.add((a, b))
            problems.append(
                Problem(
                    prompt=f"{a} + {b}",
                    answer=str(a + b),
                    metadata={
                        "range": params.range_,
                        "carry_mode": params.carry,
                        "actual_carry": _has_carry(a, b),
                    },
                )
            )
        if len(problems) < params.count:
            raise ValueError(
                f"plus: could not generate {params.count} unique problems "
                f"under constraints (got {len(problems)})"
            )
        return problems


def _has_carry(a: int, b: int) -> bool:
    while a > 0 or b > 0:
        if (a % 10) + (b % 10) >= 10:
            return True
        a //= 10
        b //= 10
    return False


def _carry_matches(a: int, b: int, mode: CarryMode) -> bool:
    if mode == "mixed":
        return True
    has = _has_carry(a, b)
    return has if mode == "yes" else not has


def _capacity(params: PlusParams) -> int:
    n = params.range_
    total = (n + 1) * (n + 2) // 2  # pairs (a, b) with a, b >= 0 and a+b <= n
    if params.carry == "mixed":
        return total
    return max(1, total // 2)


register(PlusGenerator())
```

- [ ] **Step 4: Modify `src/schulaufgaben/generators/__init__.py` to import the module**

```python
"""Generator modules — each registers itself on import."""

from schulaufgaben.generators import plus  # noqa: F401
```

- [ ] **Step 5: Run the tests, confirm they pass**

Run: `uv run pytest tests/test_plus.py -v`
Expected: 13 passed.

- [ ] **Step 6: Commit**

```bash
git add src/schulaufgaben/generators/plus.py src/schulaufgaben/generators/__init__.py tests/test_plus.py
git commit -m "Add plus generator with carry/range/uniqueness constraints"
```

---

## Task 5: `minus` generator

**Files:**
- Create: `src/schulaufgaben/generators/minus.py`
- Modify: `src/schulaufgaben/generators/__init__.py`
- Create: `tests/test_minus.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_minus.py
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
    # Just confirm it runs and answers are correct (some may be negative)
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
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_minus.py -v`
Expected: `ModuleNotFoundError: No module named 'schulaufgaben.generators.minus'`.

- [ ] **Step 3: Implement `src/schulaufgaben/generators/minus.py`**

```python
import random
from dataclasses import dataclass
from typing import Literal

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem


VALID_RANGES = (10, 20, 100, 1000)
BorrowMode = Literal["yes", "no", "mixed"]
KNOWN_PARAMS = frozenset({"range", "count", "borrow", "negative_results"})

# U+2212 MINUS SIGN — typographically correct, distinct from ASCII hyphen.
MINUS_SIGN = "−"


@dataclass(frozen=True)
class MinusParams:
    range_: int
    count: int
    borrow: BorrowMode
    negative_results: bool


class MinusGenerator:
    name = "minus"

    def parse_params(self, raw: dict[str, str]) -> MinusParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for minus: {sorted(unknown)}")
        if "range" not in raw:
            raise ValueError("minus: missing required param 'range'")
        if "count" not in raw:
            raise ValueError("minus: missing required param 'count'")
        try:
            range_ = int(raw["range"])
        except ValueError as e:
            raise ValueError(f"minus: range must be int, got {raw['range']!r}") from e
        if range_ not in VALID_RANGES:
            raise ValueError(f"minus: range must be one of {VALID_RANGES}, got {range_}")
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"minus: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"minus: count must be >= 1, got {count}")
        borrow: BorrowMode = raw.get("borrow", "mixed")  # type: ignore[assignment]
        if borrow not in ("yes", "no", "mixed"):
            raise ValueError(f"minus: borrow must be yes|no|mixed, got {borrow!r}")
        negative_results = _parse_bool(raw.get("negative_results", "false"), "negative_results")
        params = MinusParams(
            range_=range_, count=count, borrow=borrow, negative_results=negative_results
        )
        capacity = _capacity(params)
        if count > capacity:
            raise ValueError(
                f"minus: count={count} exceeds capacity {capacity} "
                f"for range={range_}, borrow={borrow}"
            )
        return params

    def describe(self) -> str:
        return (
            "minus — subtraction\n"
            "  range: 10|20|100|1000     (required)\n"
            "  count: int                (required, >=1)\n"
            "  borrow: yes|no|mixed      (default mixed)\n"
            "  negative_results: bool    (default false; if false, a >= b)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance — see plus.py for rationale.
        assert isinstance(params, MinusParams)
        seen: set[tuple[int, int]] = set()
        problems: list[Problem] = []
        max_attempts = max(1000, 200 * params.count)
        for _ in range(max_attempts):
            if len(problems) >= params.count:
                break
            a = rng.randint(0, params.range_)
            b = rng.randint(0, params.range_ if params.negative_results else a)
            if (a, b) in seen:
                continue
            if not params.negative_results and a < b:
                continue
            if not _borrow_matches(a, b, params.borrow):
                continue
            seen.add((a, b))
            problems.append(
                Problem(
                    prompt=f"{a} {MINUS_SIGN} {b}",
                    answer=str(a - b),
                    metadata={
                        "range": params.range_,
                        "borrow_mode": params.borrow,
                        "actual_borrow": _has_borrow(a, b),
                    },
                )
            )
        if len(problems) < params.count:
            raise ValueError(
                f"minus: could not generate {params.count} unique problems "
                f"under constraints (got {len(problems)})"
            )
        return problems


def _parse_bool(raw: str, name: str) -> bool:
    if raw.lower() in ("true", "yes", "1"):
        return True
    if raw.lower() in ("false", "no", "0"):
        return False
    raise ValueError(f"minus: {name} must be true|false, got {raw!r}")


def _has_borrow(a: int, b: int) -> bool:
    """Return True iff column-wise subtraction of b from a requires borrowing."""
    while a > 0 or b > 0:
        if (a % 10) < (b % 10):
            return True
        a //= 10
        b //= 10
    return False


def _borrow_matches(a: int, b: int, mode: BorrowMode) -> bool:
    if mode == "mixed":
        return True
    has = _has_borrow(a, b)
    return has if mode == "yes" else not has


def _capacity(params: MinusParams) -> int:
    n = params.range_
    if params.borrow == "mixed":
        if params.negative_results:
            return (n + 1) ** 2
        return (n + 1) * (n + 2) // 2  # pairs with a >= b >= 0, a <= n
    return _BORROW_CAPACITY[(n, params.borrow, params.negative_results)]


def _compute_borrow_capacities() -> dict[tuple[int, str, bool], int]:
    out: dict[tuple[int, str, bool], int] = {}
    for r in VALID_RANGES:
        for neg in (False, True):
            yes = no = 0
            if neg:
                pairs = ((a, b) for a in range(r + 1) for b in range(r + 1))
            else:
                pairs = ((a, b) for a in range(r + 1) for b in range(a + 1))
            for a, b in pairs:
                if _has_borrow(a, b):
                    yes += 1
                else:
                    no += 1
            out[(r, "yes", neg)] = yes
            out[(r, "no", neg)] = no
    return out


# Same fail-fast rationale as plus._CARRY_CAPACITY: closed-form heuristics
# overestimate the borrow=yes case for small ranges. Enumerate exactly.
_BORROW_CAPACITY = _compute_borrow_capacities()


register(MinusGenerator())
```

- [ ] **Step 4: Modify `src/schulaufgaben/generators/__init__.py`**

```python
"""Generator modules — each registers itself on import."""

from schulaufgaben.generators import minus, plus  # noqa: F401
```

- [ ] **Step 5: Run the tests, confirm they pass**

Run: `uv run pytest tests/test_minus.py -v`
Expected: 12 passed.

- [ ] **Step 6: Commit**

```bash
git add src/schulaufgaben/generators/minus.py src/schulaufgaben/generators/__init__.py tests/test_minus.py
git commit -m "Add minus generator with borrow/negative_results constraints"
```

---

## Task 6: `einmaleins` generator

**Files:**
- Create: `src/schulaufgaben/generators/einmaleins.py`
- Modify: `src/schulaufgaben/generators/__init__.py`
- Create: `tests/test_einmaleins.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_einmaleins.py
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
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_einmaleins.py -v`
Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Implement `src/schulaufgaben/generators/einmaleins.py`**

```python
import random
from dataclasses import dataclass

from schulaufgaben.generator import register
from schulaufgaben.problem import Problem


KNOWN_PARAMS = frozenset({"rows", "count"})

# U+00B7 MIDDLE DOT — German Grundschule multiplication symbol.
MULT_SIGN = "·"


@dataclass(frozen=True)
class EinmaleinsParams:
    rows: tuple[int, ...]   # which "row" of the multiplication table to draw the first factor from
    count: int


class EinmaleinsGenerator:
    name = "einmaleins"

    def parse_params(self, raw: dict[str, str]) -> EinmaleinsParams:
        unknown = set(raw) - KNOWN_PARAMS
        if unknown:
            raise ValueError(f"unknown params for einmaleins: {sorted(unknown)}")
        if "rows" not in raw:
            raise ValueError("einmaleins: missing required param 'rows'")
        if "count" not in raw:
            raise ValueError("einmaleins: missing required param 'count'")
        rows = _parse_rows(raw["rows"])
        try:
            count = int(raw["count"])
        except ValueError as e:
            raise ValueError(f"einmaleins: count must be int, got {raw['count']!r}") from e
        if count < 1:
            raise ValueError(f"einmaleins: count must be >= 1, got {count}")
        capacity = len(rows) * 10  # second factor is 1..10
        if count > capacity:
            raise ValueError(
                f"einmaleins: count={count} exceeds capacity {capacity} for rows={raw['rows']}"
            )
        return EinmaleinsParams(rows=rows, count=count)

    def describe(self) -> str:
        return (
            "einmaleins — multiplication tables (1..10 × rows)\n"
            "  rows: range like '2-9' | list like '2,3,7' | 'all'  (required)\n"
            "  count: int                                          (required, >=1)"
        )

    def generate(self, rng: random.Random, params: object) -> list[Problem]:
        # Protocol contravariance — see plus.py for rationale.
        assert isinstance(params, EinmaleinsParams)
        all_pairs = [(r, j) for r in params.rows for j in range(1, 11)]
        rng.shuffle(all_pairs)
        chosen = all_pairs[: params.count]
        return [
            Problem(
                prompt=f"{a} {MULT_SIGN} {b}",
                answer=str(a * b),
                metadata={"row": a, "factor": b},
            )
            for a, b in chosen
        ]


def _parse_rows(raw: str) -> tuple[int, ...]:
    raw = raw.strip()
    if raw == "all":
        return tuple(range(1, 11))
    if "-" in raw:
        parts = raw.split("-")
        if len(parts) != 2:
            raise ValueError(f"einmaleins: rows malformed range {raw!r}")
        try:
            start, end = int(parts[0]), int(parts[1])
        except ValueError as e:
            raise ValueError(f"einmaleins: rows range must be ints, got {raw!r}") from e
        if not (1 <= start <= end <= 10):
            raise ValueError(f"einmaleins: rows must satisfy 1<=start<=end<=10, got {raw!r}")
        return tuple(range(start, end + 1))
    try:
        items = tuple(int(x) for x in raw.split(","))
    except ValueError as e:
        raise ValueError(f"einmaleins: rows list must be comma-separated ints, got {raw!r}") from e
    if not items:
        raise ValueError("einmaleins: rows list is empty")
    if not all(1 <= x <= 10 for x in items):
        raise ValueError(f"einmaleins: rows entries must be 1..10, got {raw!r}")
    return items


register(EinmaleinsGenerator())
```

- [ ] **Step 4: Modify `src/schulaufgaben/generators/__init__.py`**

```python
"""Generator modules — each registers itself on import."""

from schulaufgaben.generators import einmaleins, minus, plus  # noqa: F401
```

- [ ] **Step 5: Run the tests, confirm they pass**

Run: `uv run pytest tests/test_einmaleins.py -v`
Expected: 11 passed.

- [ ] **Step 6: Commit**

```bash
git add src/schulaufgaben/generators/einmaleins.py src/schulaufgaben/generators/__init__.py tests/test_einmaleins.py
git commit -m "Add einmaleins generator (multiplication tables)"
```

---

## Task 7: `division` generator

**Files:**
- Create: `src/schulaufgaben/generators/division.py`
- Modify: `src/schulaufgaben/generators/__init__.py`
- Create: `tests/test_division.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_division.py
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
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_division.py -v`
Expected: `ModuleNotFoundError`.

- [ ] **Step 3: Implement `src/schulaufgaben/generators/division.py`**

```python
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
```

- [ ] **Step 4: Modify `src/schulaufgaben/generators/__init__.py`**

```python
"""Generator modules — each registers itself on import."""

from schulaufgaben.generators import division, einmaleins, minus, plus  # noqa: F401
```

- [ ] **Step 5: Run the tests, confirm they pass**

Run: `uv run pytest tests/test_division.py -v`
Expected: 10 passed.

- [ ] **Step 6: Commit**

```bash
git add src/schulaufgaben/generators/division.py src/schulaufgaben/generators/__init__.py tests/test_division.py
git commit -m "Add division generator with optional remainder support"
```

---

## Task 8: Typst templates

**Files:**
- Create: `src/schulaufgaben/templates/lib.typ`
- Create: `src/schulaufgaben/templates/worksheet.typ`
- Create: `src/schulaufgaben/templates/loesungen.typ`

These three files are pure Typst — no Python tests run against them yet (Task 9's smoke test exercises them end-to-end). The acceptance check at this step is: `typst compile` succeeds against a hand-written sample data file.

- [ ] **Step 1: Write `src/schulaufgaben/templates/lib.typ`**

```typst
// Shared layout helpers.

#let font-size-for(klasse) = {
  if klasse == none { 14pt }
  else if klasse <= 1 { 18pt }
  else if klasse <= 2 { 16pt }
  else if klasse <= 3 { 14pt }
  else { 12pt }
}

#let cols-for(klasse) = {
  if klasse == none { 3 }
  else if klasse <= 1 { 4 }
  else if klasse <= 3 { 3 }
  else { 2 }
}

#let header(title, klasse) = {
  align(center)[#text(weight: "bold", size: 1.4em)[#title]]
  if klasse != none {
    align(center)[Klasse #klasse]
  }
  v(0.6em)
  grid(
    columns: (1fr, 1fr),
    [Name: #h(0.5em) #box(width: 1fr, repeat[.])],
    [Datum: #h(0.5em) #box(width: 1fr, repeat[.])],
  )
  v(1em)
}

#let footer(seed) = {
  align(right)[#text(size: 0.7em, fill: gray)[seed=#seed · #datetime.today().display()]]
}

#let problem-cell(prompt, answer-text, with-answers) = {
  if with-answers {
    [#prompt = #answer-text]
  } else {
    [#prompt = #box(width: 3em, stroke: (bottom: 0.5pt))[#h(1pt)]]
  }
}

#let problem-grid(problems, cols, with-answers) = {
  grid(
    columns: cols,
    gutter: 1.2em,
    ..problems.map(p => problem-cell(p.prompt, p.answer, with-answers)),
  )
}
```

- [ ] **Step 2: Write `src/schulaufgaben/templates/worksheet.typ`**

```typst
#import "lib.typ": cols-for, font-size-for, footer, header, problem-grid

#let data = json(sys.inputs.data)

#set page(paper: "a4", margin: 1.8cm, footer: footer(data.seed))
#set text(font: "DejaVu Sans", size: font-size-for(data.klasse))

#header(data.title, data.klasse)

#for section in data.sections {
  if data.sections.len() > 1 {
    v(0.4em)
    text(weight: "bold", size: 1.1em)[#section.title]
    v(0.3em)
  }
  problem-grid(section.problems, cols-for(data.klasse), false)
  v(1em)
}
```

- [ ] **Step 3: Write `src/schulaufgaben/templates/loesungen.typ`**

```typst
#import "lib.typ": cols-for, font-size-for, footer, header, problem-grid

#let data = json(sys.inputs.data)

#set page(paper: "a4", margin: 1.8cm, footer: footer(data.seed))
#set text(font: "DejaVu Sans", size: font-size-for(data.klasse))

#header([#data.title — Lösungen], data.klasse)

#for section in data.sections {
  if data.sections.len() > 1 {
    v(0.4em)
    text(weight: "bold", size: 1.1em)[#section.title]
    v(0.3em)
  }
  problem-grid(section.problems, cols-for(data.klasse), true)
  v(1em)
}
```

- [ ] **Step 4: Manually verify the templates compile**

Run:
```bash
mkdir -p /tmp/typst-smoke && cp src/schulaufgaben/templates/*.typ /tmp/typst-smoke/
cat > /tmp/typst-smoke/data.json <<'JSON'
{
  "title": "Klasse 2 — Smoke Test",
  "klasse": 2,
  "seed": 42,
  "sections": [
    {
      "type": "plus",
      "title": "Plus",
      "problems": [
        {"prompt": "3 + 4", "answer": "7", "metadata": {}},
        {"prompt": "12 + 5", "answer": "17", "metadata": {}}
      ]
    }
  ]
}
JSON
typst compile --root /tmp/typst-smoke /tmp/typst-smoke/worksheet.typ /tmp/typst-smoke/worksheet.pdf --input data=/tmp/typst-smoke/data.json
typst compile --root /tmp/typst-smoke /tmp/typst-smoke/loesungen.typ /tmp/typst-smoke/loesungen.pdf --input data=/tmp/typst-smoke/data.json
ls -la /tmp/typst-smoke/*.pdf
```

Expected: both PDFs are produced with non-zero size. If Typst errors, fix the template before committing. (Open them in a viewer to eyeball the layout — this is the only purely-visual checkpoint in the plan.)

- [ ] **Step 5: Commit**

```bash
git add src/schulaufgaben/templates/lib.typ src/schulaufgaben/templates/worksheet.typ src/schulaufgaben/templates/loesungen.typ
git commit -m "Add Typst templates: lib, worksheet, loesungen"
```

---

## Task 9: Renderer (Python ↔ Typst)

**Files:**
- Create: `src/schulaufgaben/render.py`
- Create: `tests/test_render.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_render.py
import random
from pathlib import Path

import pytest

from schulaufgaben.generators.plus import PlusGenerator
from schulaufgaben.problem import Section, Worksheet
from schulaufgaben.render import RendererError, render


def _build_worksheet(seed: int = 42) -> Worksheet:
    gen = PlusGenerator()
    params = gen.parse_params({"range": "100", "count": "6"})
    problems = gen.generate(random.Random(seed), params)
    section = Section(type="plus", title="Plus", problems=problems)
    return Worksheet(title="Test Sheet", klasse=2, sections=[section], seed=seed)


@pytest.mark.requires_typst
def test_render_produces_both_pdfs(tmp_path: Path):
    worksheet = _build_worksheet()
    out = tmp_path / "smoke"
    paths = render(worksheet, str(out))
    assert paths == (tmp_path / "smoke.pdf", tmp_path / "smoke-loesungen.pdf")
    assert paths[0].exists() and paths[0].stat().st_size > 0
    assert paths[1].exists() and paths[1].stat().st_size > 0


@pytest.mark.requires_typst
def test_render_is_byte_identical_for_same_seed(tmp_path: Path):
    a_paths = render(_build_worksheet(seed=99), str(tmp_path / "a"))
    b_paths = render(_build_worksheet(seed=99), str(tmp_path / "b"))
    # Note: PDFs include a creation date; Typst's output is typically deterministic
    # given identical inputs and the same Typst version, but if this test flakes we
    # tighten determinism by setting SOURCE_DATE_EPOCH in render.py.
    assert a_paths[0].read_bytes() == b_paths[0].read_bytes()
    assert a_paths[1].read_bytes() == b_paths[1].read_bytes()


def test_render_raises_when_typst_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("shutil.which", lambda name: None)
    with pytest.raises(RendererError, match="typst"):
        render(_build_worksheet(), str(tmp_path / "out"))
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_render.py -v`
Expected: `ModuleNotFoundError: No module named 'schulaufgaben.render'`.

- [ ] **Step 3: Implement `src/schulaufgaben/render.py`**

```python
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict
from importlib import resources
from pathlib import Path

from schulaufgaben.problem import Worksheet


class RendererError(RuntimeError):
    """Raised when rendering the worksheet PDFs fails."""


def render(worksheet: Worksheet, output_basename: str) -> tuple[Path, Path]:
    """Render a worksheet to two PDFs: blank worksheet and Lösungen.

    Returns absolute paths (worksheet_pdf, loesungen_pdf).
    """
    typst = shutil.which("typst")
    if typst is None:
        raise RendererError(
            "typst binary not found on PATH. Install via your package manager "
            "(e.g. `dnf install typst`) or from https://typst.app/"
        )

    worksheet_pdf = Path(f"{output_basename}.pdf").resolve()
    loesungen_pdf = Path(f"{output_basename}-loesungen.pdf").resolve()

    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        # Copy templates into the working dir so `import "lib.typ"` resolves.
        templates_pkg = resources.files("schulaufgaben.templates")
        for name in ("lib.typ", "worksheet.typ", "loesungen.typ"):
            (td / name).write_text(templates_pkg.joinpath(name).read_text(encoding="utf-8"))

        data_path = td / "data.json"
        data_path.write_text(
            json.dumps(_to_dict(worksheet), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        env = dict(os.environ)
        # Make Typst output deterministic by pinning the embedded creation timestamp.
        env.setdefault("SOURCE_DATE_EPOCH", "0")

        # Typst joins `--root` with the value of sys.inputs.data when the template
        # uses it as a file path, so we pass a path relative to --root.
        # data.json was written into td (which is also --root), so just the basename
        # is correct here.
        _run(
            typst,
            [
                "compile",
                "--root", str(td),
                str(td / "worksheet.typ"),
                str(worksheet_pdf),
                "--input", "data=data.json",
            ],
            env=env,
        )
        _run(
            typst,
            [
                "compile",
                "--root", str(td),
                str(td / "loesungen.typ"),
                str(loesungen_pdf),
                "--input", "data=data.json",
            ],
            env=env,
        )

    return worksheet_pdf, loesungen_pdf


def _to_dict(worksheet: Worksheet) -> dict:
    return asdict(worksheet)


def _run(typst: str, args: list[str], env: dict[str, str]) -> None:
    proc = subprocess.run(
        [typst, *args],
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RendererError(
            f"typst exited with status {proc.returncode}\n"
            f"command: {typst} {' '.join(args)}\n"
            f"stderr:\n{proc.stderr}"
        )
```

- [ ] **Step 4: Run the tests, confirm they pass**

Run: `uv run pytest tests/test_render.py -v`
Expected on a host with `typst` installed: 3 passed. On a host without `typst`: 1 passed, 2 skipped (the `requires_typst`-marked tests are skipped by `conftest.py`).

If the byte-identical test flakes, investigate `SOURCE_DATE_EPOCH` propagation; the test is documented to surface determinism regressions.

- [ ] **Step 5: Commit**

```bash
git add src/schulaufgaben/render.py tests/test_render.py
git commit -m "Add Python↔Typst renderer with deterministic SOURCE_DATE_EPOCH"
```

---

## Task 10: CLI section-spec parser

**Files:**
- Create: `src/schulaufgaben/cli.py` (initial; expanded in Task 11)
- Create: `tests/test_cli.py` (initial; expanded in Task 11)

This task lands the *parser* — the function that turns one positional `type:k=v,k=v` argument into a `(type, dict[str, str])` pair. Subcommand wiring happens in Task 11.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_cli.py
import pytest

from schulaufgaben.cli import SectionSpecError, parse_section_spec


def test_parse_section_spec_simple():
    name, params = parse_section_spec("plus:range=100,count=10")
    assert name == "plus"
    assert params == {"range": "100", "count": "10"}


def test_parse_section_spec_no_params():
    name, params = parse_section_spec("plus:")
    assert name == "plus"
    assert params == {}


def test_parse_section_spec_single_param():
    name, params = parse_section_spec("einmaleins:rows=2-9")
    assert name == "einmaleins"
    assert params == {"rows": "2-9"}


def test_parse_section_spec_rejects_missing_colon():
    with pytest.raises(SectionSpecError, match="missing ':'"):
        parse_section_spec("plus")


def test_parse_section_spec_rejects_empty_type():
    with pytest.raises(SectionSpecError, match="empty type"):
        parse_section_spec(":range=100")


def test_parse_section_spec_rejects_malformed_kv():
    with pytest.raises(SectionSpecError, match="expected k=v"):
        parse_section_spec("plus:range=100,bogus")


def test_parse_section_spec_rejects_duplicate_keys():
    with pytest.raises(SectionSpecError, match="duplicate"):
        parse_section_spec("plus:range=100,range=20")
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_cli.py -v`
Expected: `ModuleNotFoundError: No module named 'schulaufgaben.cli'`.

- [ ] **Step 3: Implement `src/schulaufgaben/cli.py` (parser-only stub)**

```python
class SectionSpecError(ValueError):
    """Raised when a section spec like `type:k=v,k=v` is malformed."""


def parse_section_spec(spec: str) -> tuple[str, dict[str, str]]:
    """Parse a single positional section spec into (type, params)."""
    if ":" not in spec:
        raise SectionSpecError(f"section spec missing ':' (got {spec!r})")
    type_, _, body = spec.partition(":")
    if not type_:
        raise SectionSpecError(f"section spec has empty type (got {spec!r})")
    params: dict[str, str] = {}
    if body:
        for kv in body.split(","):
            if "=" not in kv:
                raise SectionSpecError(
                    f"section {type_!r}: expected k=v, got {kv!r}"
                )
            k, _, v = kv.partition("=")
            if not k:
                raise SectionSpecError(f"section {type_!r}: empty key in {kv!r}")
            if k in params:
                raise SectionSpecError(f"section {type_!r}: duplicate key {k!r}")
            params[k] = v
    return type_, params


def main(argv: list[str] | None = None) -> int:
    """Stub — fleshed out in Task 11."""
    raise NotImplementedError("CLI main is implemented in Task 11")
```

- [ ] **Step 4: Run the tests, confirm they pass**

Run: `uv run pytest tests/test_cli.py -v`
Expected: 7 passed.

- [ ] **Step 5: Commit**

```bash
git add src/schulaufgaben/cli.py tests/test_cli.py
git commit -m "Add section-spec parser (type:k=v,k=v)"
```

---

## Task 11: CLI subcommands (`generate`, `list`, `describe`)

**Files:**
- Modify: `src/schulaufgaben/cli.py`
- Modify: `tests/test_cli.py`

- [ ] **Step 1: Append the failing tests**

Add the following to `tests/test_cli.py`. Imports go at the top of the file (merge with the existing imports); test functions go below the existing parser tests.

```python
# additional imports (top of tests/test_cli.py)
from pathlib import Path

from schulaufgaben.cli import build_worksheet, main
```

```python
# additional test functions (below the existing parser tests)
def test_list_subcommand_prints_all_generators(capsys: pytest.CaptureFixture[str]):
    rc = main(["list"])
    assert rc == 0
    out = capsys.readouterr().out
    for name in ("plus", "minus", "einmaleins", "division"):
        assert name in out


def test_describe_subcommand_prints_schema(capsys: pytest.CaptureFixture[str]):
    rc = main(["describe", "plus"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "plus" in out
    assert "range" in out
    assert "carry" in out


def test_describe_unknown_type_errors(capsys: pytest.CaptureFixture[str]):
    rc = main(["describe", "addition"])
    assert rc != 0
    err = capsys.readouterr().err
    assert "unknown" in err.lower()


def test_generate_rejects_empty_section_list(capsys: pytest.CaptureFixture[str]):
    rc = main(["generate", "-o", "out", "--seed", "42"])
    assert rc != 0
    err = capsys.readouterr().err
    assert "section" in err.lower()


def test_generate_rejects_invalid_klasse(capsys: pytest.CaptureFixture[str]):
    # argparse exits via SystemExit on `choices` violations rather than returning,
    # so we catch the exception and inspect its code + stderr.
    with pytest.raises(SystemExit) as exc_info:
        main([
            "generate", "-o", "out", "--seed", "42",
            "--klasse", "5", "plus:range=10,count=3",
        ])
    assert exc_info.value.code != 0
    err = capsys.readouterr().err
    assert "klasse" in err.lower()


def test_build_worksheet_assembles_sections():
    worksheet = build_worksheet(
        seed=42,
        klasse=2,
        title=None,
        section_specs=["plus:range=100,count=5", "minus:range=100,count=5"],
    )
    assert worksheet.seed == 42
    assert worksheet.klasse == 2
    assert len(worksheet.sections) == 2
    assert worksheet.sections[0].type == "plus"
    assert worksheet.sections[0].title == "Plus"
    assert worksheet.sections[1].type == "minus"
    assert worksheet.sections[1].title == "Minus"
    assert len(worksheet.sections[0].problems) == 5
    assert len(worksheet.sections[1].problems) == 5


def test_build_worksheet_default_title_single_section():
    worksheet = build_worksheet(
        seed=42, klasse=None, title=None,
        section_specs=["plus:range=10,count=3"],
    )
    assert "Plus" in worksheet.title


def test_build_worksheet_default_title_multi_section():
    worksheet = build_worksheet(
        seed=42, klasse=2, title=None,
        section_specs=["plus:range=10,count=3", "minus:range=10,count=3"],
    )
    assert "Plus" in worksheet.title and "Minus" in worksheet.title


def test_build_worksheet_explicit_title_used_verbatim():
    worksheet = build_worksheet(
        seed=42, klasse=2, title="Übung 14",
        section_specs=["plus:range=10,count=3"],
    )
    assert worksheet.title == "Übung 14"


def test_build_worksheet_unknown_section_type_errors():
    with pytest.raises(KeyError, match="unknown problem type"):
        build_worksheet(
            seed=42, klasse=None, title=None,
            section_specs=["addition:range=10,count=3"],
        )


@pytest.mark.requires_typst
def test_generate_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    rc = main([
        "generate", "-o", "smoke", "--seed", "42", "--klasse", "2",
        "plus:range=100,count=4",
    ])
    assert rc == 0
    assert (tmp_path / "smoke.pdf").exists()
    assert (tmp_path / "smoke-loesungen.pdf").exists()
```

- [ ] **Step 2: Run the tests, confirm they fail**

Run: `uv run pytest tests/test_cli.py -v`
Expected: tests added in this step fail (most with `NotImplementedError` or `ImportError` for `build_worksheet`); existing parser tests still pass.

- [ ] **Step 3: Replace `src/schulaufgaben/cli.py` with the full implementation**

```python
import argparse
import random
import sys

import schulaufgaben.generators  # noqa: F401 — populates the registry
from schulaufgaben.generator import REGISTRY, all_names, get
from schulaufgaben.problem import Section, Worksheet
from schulaufgaben.render import RendererError, render


SECTION_TITLES = {
    "plus": "Plus",
    "minus": "Minus",
    "einmaleins": "Einmaleins",
    "division": "Geteilt",
}


class SectionSpecError(ValueError):
    """Raised when a section spec like `type:k=v,k=v` is malformed."""


def parse_section_spec(spec: str) -> tuple[str, dict[str, str]]:
    """Parse a single positional section spec into (type, params)."""
    if ":" not in spec:
        raise SectionSpecError(f"section spec missing ':' (got {spec!r})")
    type_, _, body = spec.partition(":")
    if not type_:
        raise SectionSpecError(f"section spec has empty type (got {spec!r})")
    params: dict[str, str] = {}
    if body:
        for kv in body.split(","):
            if "=" not in kv:
                raise SectionSpecError(f"section {type_!r}: expected k=v, got {kv!r}")
            k, _, v = kv.partition("=")
            if not k:
                raise SectionSpecError(f"section {type_!r}: empty key in {kv!r}")
            if k in params:
                raise SectionSpecError(f"section {type_!r}: duplicate key {k!r}")
            params[k] = v
    return type_, params


def build_worksheet(
    seed: int,
    klasse: int | None,
    title: str | None,
    section_specs: list[str],
) -> Worksheet:
    rng = random.Random(seed)
    sections: list[Section] = []
    for raw in section_specs:
        type_, raw_params = parse_section_spec(raw)
        gen = get(type_)
        params = gen.parse_params(raw_params)
        problems = gen.generate(rng, params)
        sections.append(
            Section(
                type=type_,
                title=SECTION_TITLES.get(type_, type_),
                problems=problems,
            )
        )
    if title is None:
        title = " · ".join(s.title or s.type for s in sections)
    return Worksheet(title=title, klasse=klasse, sections=sections, seed=seed)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="schulaufgaben",
        description="Generate Grundschule arithmetic worksheets as paired PDFs.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True, metavar="COMMAND")

    gen_p = sub.add_parser("generate", help="generate worksheet PDFs")
    gen_p.add_argument("-o", "--output", default=None, metavar="NAME",
                       help="output basename (default: schulaufgaben-<seed>)")
    gen_p.add_argument("--seed", type=int, default=None,
                       help="random seed (default: a random 31-bit int)")
    gen_p.add_argument("--klasse", type=int, default=None, choices=(1, 2, 3, 4),
                       help="grade level 1..4 (controls font size and column count)")
    gen_p.add_argument("--title", default=None, help="optional sheet title")
    gen_p.add_argument("sections", nargs="*", metavar="SECTION",
                       help="one or more section specs: type:k=v,k=v")

    list_p = sub.add_parser("list", help="list registered problem types")
    list_p.set_defaults()  # no extra args

    desc_p = sub.add_parser("describe", help="show parameter schema for a problem type")
    desc_p.add_argument("type", help="problem type name")

    return parser


def _cmd_list() -> int:
    for name in all_names():
        print(name)
    return 0


def _cmd_describe(type_: str) -> int:
    try:
        gen = get(type_)
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(gen.describe())
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    if not args.sections:
        print("error: generate requires at least one section spec", file=sys.stderr)
        return 2
    seed = args.seed if args.seed is not None else random.randint(0, 2**31 - 1)
    output_basename = args.output if args.output is not None else f"schulaufgaben-{seed}"
    try:
        worksheet = build_worksheet(
            seed=seed,
            klasse=args.klasse,
            title=args.title,
            section_specs=args.sections,
        )
    except (SectionSpecError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    try:
        worksheet_pdf, loesungen_pdf = render(worksheet, output_basename)
    except RendererError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"wrote {worksheet_pdf}")
    print(f"wrote {loesungen_pdf}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "list":
        return _cmd_list()
    if args.cmd == "describe":
        return _cmd_describe(args.type)
    if args.cmd == "generate":
        return _cmd_generate(args)
    parser.error(f"unknown command {args.cmd!r}")
    return 2  # unreachable; argparse exits
```

- [ ] **Step 4: Run all tests, confirm they pass**

Run: `uv run pytest -v`
Expected on a host with `typst` installed: all tests pass. Without `typst`: `requires_typst`-marked tests are skipped, the rest pass.

- [ ] **Step 5: Lint and type-check**

Run: `uv run ruff check . && uv run ruff format --check . && uv run basedpyright`
Expected: no findings. Fix anything reported (typically: import sorting, unused imports).

- [ ] **Step 6: Commit**

```bash
git add src/schulaufgaben/cli.py tests/test_cli.py
git commit -m "Wire CLI: generate, list, describe subcommands"
```

---

## Task 12: README and end-to-end smoke

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write `README.md`**

```markdown
# schulaufgaben-generator

Stateless CLI that produces paired PDFs of German Grundschule (Klasse 1–4) arithmetic
practice sheets — one blank worksheet, one Lösungen answer key.

## Install

Requires Python 3.12+ and the [Typst](https://typst.app/) binary on your PATH.

```sh
# Clone, then:
uv tool install .
typst --version    # confirm typst is available
```

## Usage

```sh
schulaufgaben generate -o klasse2-uebung --seed 42 --klasse 2 \
    plus:range=100,count=15,carry=mixed \
    minus:range=100,count=15,borrow=mixed
```

Produces `klasse2-uebung.pdf` (blank) and `klasse2-uebung-loesungen.pdf` (filled).

### Other subcommands

```sh
schulaufgaben list                 # list registered problem types
schulaufgaben describe einmaleins  # show parameters for a problem type
```

### Section spec grammar

Each positional argument to `generate` is one section in the format:

```
<type>:<k>=<v>[,<k>=<v>...]
```

No spaces inside a section spec. See `schulaufgaben describe <type>` for each
generator's parameters.

## Reproducibility

Pass `--seed N` to lock the output. The same seed and the same section specs
produce byte-identical PDFs (verified by the test suite).

## Development

```sh
uv sync --all-extras
uv run pytest             # full test suite (typst-dependent tests auto-skip if absent)
uv run ruff check .
uv run basedpyright
```

The design spec lives at `docs/superpowers/specs/2026-05-09-schulaufgaben-generator-design.md`.
```

- [ ] **Step 2: Run the full test suite once more for the record**

Run: `uv run pytest -v`
Expected: full suite green (skipping `requires_typst` tests if Typst is missing).

- [ ] **Step 3: Manually invoke the CLI end-to-end**

Run:
```bash
uv run schulaufgaben list
uv run schulaufgaben describe plus
uv run schulaufgaben generate -o /tmp/k2-smoke --seed 42 --klasse 2 \
    plus:range=100,count=10,carry=mixed \
    minus:range=100,count=10,borrow=mixed
ls -la /tmp/k2-smoke*.pdf
```

Expected: both PDFs are produced with non-zero size; opening them shows the worksheet has blanks and the Lösungen has filled answers.

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "Add README with install/usage/development instructions"
```

---

## Task 13: CLAUDE.md

**Files:**
- Create: `CLAUDE.md`

This is the file the original `/init` task asked for, written *after* the MVP exists so it documents what's actually in the tree rather than aspirations.

- [ ] **Step 1: Write `CLAUDE.md`**

```markdown
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Stateless CLI that generates Grundschule (Klasse 1–4) arithmetic practice PDFs as paired worksheet/Lösungen files. German output, English code.

The full design and the YAGNI list (what is deliberately *not* in v1) are in `docs/superpowers/specs/2026-05-09-schulaufgaben-generator-design.md` — read that before proposing scope expansions.

## Common commands

```sh
uv sync --all-extras           # bootstrap the venv
uv run pytest -v               # full test suite (typst-marked tests skip when typst is absent)
uv run pytest tests/test_plus.py -v   # one generator's tests
uv run ruff check .
uv run ruff format --check .
uv run basedpyright
uv run schulaufgaben list      # try the CLI from the venv
```

## Architecture (the seams that matter)

- **`src/schulaufgaben/generator.py`** — `Generator` Protocol + module-level `REGISTRY`. `get(name)` returns a generator with a `did-you-mean` suggestion on miss.
- **`src/schulaufgaben/generators/*.py`** — one file per problem type (`plus`, `minus`, `einmaleins`, `division`). Each is a pure function `(rng, params) -> list[Problem]` and registers itself on import. They never touch I/O or rendering.
- **`src/schulaufgaben/render.py`** — only place that knows about Typst. Serialises `Worksheet` → JSON, copies templates into a tempdir, runs `typst compile` twice (once per output PDF) with `SOURCE_DATE_EPOCH=0` for byte-deterministic output.
- **`src/schulaufgaben/templates/{lib,worksheet,loesungen}.typ`** — package-data Typst templates. Layout helpers in `lib.typ`; the two entry points share data and differ only in per-cell rendering.
- **`src/schulaufgaben/cli.py`** — argparse with three subcommands: `generate`, `list`, `describe`. Section specs (`type:k=v,k=v`) are parsed by `parse_section_spec` and dispatched through `build_worksheet`.

The hard rule: **generators own answer correctness; the renderer is a dumb passthrough; the CLI never does math.** Test failures should localise to one layer.

## Testing conventions

- One `tests/test_<generator>.py` per generator. Each suite covers: count exactness, constraint compliance, correctness (re-derive the answer from the prompt and compare), uniqueness, determinism, capacity-overrun errors, parameter validation.
- Tests that shell out to Typst are decorated `@pytest.mark.requires_typst` and auto-skip via `tests/conftest.py` when the binary is missing.
- Generators must raise *in `parse_params`* (before any sampling) for impossible counts. Add a regression test if you encounter a case where this validation is missed.

## Adding a new problem type

1. Create `src/schulaufgaben/generators/<name>.py` implementing the `Generator` protocol; call `register(<Name>Generator())` at module bottom.
2. Add the import to `src/schulaufgaben/generators/__init__.py` so the registry self-populates.
3. Add a German section title to `SECTION_TITLES` in `cli.py`.
4. Write `tests/test_<name>.py` mirroring the existing generator test files.
5. Run `uv run pytest -v` and `uv run basedpyright`.

## What is *not* in scope for v1

Sachaufgaben, units (Geld/Zeit/Längen), geometry, web UI, multi-child progress tracking, YAML presets, plugins, i18n, custom fonts, colour. Adding any of these is a spec discussion. The full list lives in the design spec under "Out-of-scope (YAGNI list)".
```

- [ ] **Step 2: Commit**

```bash
git add CLAUDE.md
git commit -m "Add CLAUDE.md with architecture overview and dev workflow"
```

---

## Final verification

- [ ] **Run the full suite one last time:** `uv run pytest -v`
- [ ] **Run lint + type-check:** `uv run ruff check . && uv run ruff format --check . && uv run basedpyright`
- [ ] **Confirm the CLI works from a fresh shell:** `uv run schulaufgaben generate -o /tmp/final-smoke --seed 1 --klasse 2 plus:range=100,count=5`
- [ ] **`git log --oneline`** should show ~13 atomic commits, each described by what it adds.
