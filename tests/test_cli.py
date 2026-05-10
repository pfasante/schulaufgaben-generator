from pathlib import Path

import pytest

from schulaufgaben.cli import SectionSpecError, build_worksheet, main, parse_section_spec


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
        main(
            [
                "generate",
                "-o",
                "out",
                "--seed",
                "42",
                "--klasse",
                "5",
                "plus:range=10,count=3",
            ]
        )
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
        seed=42,
        klasse=None,
        title=None,
        section_specs=["plus:range=10,count=3"],
    )
    assert "Plus" in worksheet.title


def test_build_worksheet_default_title_multi_section():
    worksheet = build_worksheet(
        seed=42,
        klasse=2,
        title=None,
        section_specs=["plus:range=10,count=3", "minus:range=10,count=3"],
    )
    assert "Plus" in worksheet.title and "Minus" in worksheet.title


def test_build_worksheet_explicit_title_used_verbatim():
    worksheet = build_worksheet(
        seed=42,
        klasse=2,
        title="Übung 14",
        section_specs=["plus:range=10,count=3"],
    )
    assert worksheet.title == "Übung 14"


def test_build_worksheet_unknown_section_type_errors():
    with pytest.raises(KeyError, match="unknown problem type"):
        build_worksheet(
            seed=42,
            klasse=None,
            title=None,
            section_specs=["addition:range=10,count=3"],
        )


@pytest.mark.requires_typst
def test_generate_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    rc = main(
        [
            "generate",
            "-o",
            "smoke",
            "--seed",
            "42",
            "--klasse",
            "2",
            "plus:range=100,count=4",
        ]
    )
    assert rc == 0
    assert (tmp_path / "smoke.pdf").exists()
    assert (tmp_path / "smoke-loesungen.pdf").exists()


# Lost-section-spec detection (regression for the obsidian TODO).

def test_lost_section_spec_emits_helpful_error(capsys: pytest.CaptureFixture[str]):
    # Reproduce the shell-splitting bug: unquoted `-o foo-`date`` produces
    # multiple words. The early positionals (a, b) fill the `sections` arg
    # greedily; once `--klasse` interleaves, argparse's plain `parse_args`
    # treats further positionals as unrecognized — that's where the real
    # section specs get stranded.
    rc = main(
        [
            "generate",
            "-o",
            "name",
            "a",
            "b",
            "--klasse",
            "2",
            "plus:range=10,count=3",
            "minus:range=10,count=3",
        ]
    )
    assert rc != 0
    err = capsys.readouterr().err.lower()
    assert "section spec" in err
    assert "plus:" in err
    assert "minus:" in err
    assert "hint" in err
    assert "quote" in err


def test_unknown_args_without_section_specs_falls_through_to_argparse(
    capsys: pytest.CaptureFixture[str],
):
    # When unknown args are NOT section-spec-shaped (e.g. a typo'd flag),
    # the user gets argparse's default 'unrecognized arguments' error
    # (via parser.error → SystemExit).
    with pytest.raises(SystemExit):
        main(["generate", "--klasse", "2", "--bogus-typo", "plus:range=10,count=3"])
    err = capsys.readouterr().err.lower()
    assert "unrecognized" in err or "bogus" in err


