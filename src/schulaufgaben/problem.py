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
