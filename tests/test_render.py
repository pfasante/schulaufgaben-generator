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
