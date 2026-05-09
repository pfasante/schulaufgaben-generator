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
