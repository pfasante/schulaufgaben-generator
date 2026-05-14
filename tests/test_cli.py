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
    name, params = parse_section_spec("einmaleins:factors=2-9")
    assert name == "einmaleins"
    assert params == {"factors": "2-9"}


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
                "--range",
                "10",
                "--klasse",
                "5",
                "plus:count=3",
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
        section_specs=["plus:count=5", "minus:count=5"],
        range_=100,
    )
    assert worksheet.seed == 42
    assert worksheet.klasse == 2
    assert worksheet.range_ == 100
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
        section_specs=["plus:count=3"],
        range_=10,
    )
    assert "Plus" in worksheet.title


def test_build_worksheet_default_title_multi_section():
    worksheet = build_worksheet(
        seed=42,
        klasse=2,
        title=None,
        section_specs=["plus:count=3", "minus:count=3"],
        range_=10,
    )
    assert "Plus" in worksheet.title and "Minus" in worksheet.title


def test_build_worksheet_explicit_title_used_verbatim():
    worksheet = build_worksheet(
        seed=42,
        klasse=2,
        title="Übung 14",
        section_specs=["plus:count=3"],
        range_=10,
    )
    assert worksheet.title == "Übung 14"


def test_build_worksheet_unknown_section_type_errors():
    with pytest.raises(KeyError, match="unknown problem type"):
        build_worksheet(
            seed=42,
            klasse=None,
            title=None,
            section_specs=["addition:count=3"],
            range_=10,
        )


def test_build_worksheet_rejects_range_in_section_spec():
    with pytest.raises(SectionSpecError, match="'range' is no longer accepted"):
        build_worksheet(
            seed=42,
            klasse=None,
            title=None,
            section_specs=["plus:range=100,count=3"],
            range_=100,
        )


def test_build_worksheet_requires_range_when_plus_or_minus_present():
    with pytest.raises(SectionSpecError, match="require --range"):
        build_worksheet(
            seed=42,
            klasse=None,
            title=None,
            section_specs=["plus:count=3"],
            range_=None,
        )


def test_build_worksheet_range_not_required_for_einmaleins_only():
    # No plus/minus → --range may be omitted.
    worksheet = build_worksheet(
        seed=42,
        klasse=None,
        title=None,
        section_specs=["einmaleins:factors=2-9,count=3"],
        range_=None,
    )
    assert worksheet.range_ is None
    assert len(worksheet.sections) == 1


def test_build_worksheet_stores_range_on_worksheet():
    worksheet = build_worksheet(
        seed=42,
        klasse=2,
        title=None,
        section_specs=["plus:count=3"],
        range_=100,
    )
    assert worksheet.range_ == 100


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
            "--range",
            "100",
            "plus:count=4",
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
            "--range",
            "10",
            "plus:count=3",
            "minus:count=3",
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
        main(["generate", "--klasse", "2", "--range", "10", "--bogus-typo", "plus:count=3"])
    err = capsys.readouterr().err.lower()
    assert "unrecognized" in err or "bogus" in err


# --mix flag: merge all sections into one randomly-ordered list, no headings.


def test_build_worksheet_mix_combines_into_single_section():
    ws = build_worksheet(
        seed=42,
        klasse=2,
        title=None,
        section_specs=["plus:count=3", "minus:count=3"],
        mix=True,
        range_=10,
    )
    assert len(ws.sections) == 1
    assert len(ws.sections[0].problems) == 6
    assert ws.sections[0].type == "mix"
    assert ws.sections[0].title == "Gemischt"
    prompts = [p.prompt for p in ws.sections[0].problems]
    assert any("+" in p for p in prompts)
    assert any("−" in p for p in prompts)  # U+2212


def test_build_worksheet_mix_default_title():
    ws = build_worksheet(
        seed=42,
        klasse=2,
        title=None,
        section_specs=["plus:count=3", "minus:count=3"],
        mix=True,
        range_=10,
    )
    assert ws.title == "Gemischt"


def test_build_worksheet_mix_explicit_title_used():
    ws = build_worksheet(
        seed=42,
        klasse=2,
        title="Übung 1",
        section_specs=["plus:count=3", "minus:count=3"],
        mix=True,
        range_=10,
    )
    assert ws.title == "Übung 1"


def test_build_worksheet_mix_actually_shuffles():
    # Same problems, different order between mix=False (concatenated) and mix=True.
    specs = ["plus:count=10", "minus:count=10"]
    no_mix = build_worksheet(
        seed=42, klasse=2, title=None, section_specs=specs, mix=False, range_=100
    )
    no_mix_order = [p.prompt for s in no_mix.sections for p in s.problems]
    mixed = build_worksheet(
        seed=42, klasse=2, title=None, section_specs=specs, mix=True, range_=100
    )
    mixed_order = [p.prompt for p in mixed.sections[0].problems]
    assert sorted(no_mix_order) == sorted(mixed_order)
    assert no_mix_order != mixed_order  # 20 problems, shuffle should always reorder


def test_build_worksheet_mix_deterministic():
    specs = ["plus:count=5", "minus:count=5"]
    a = build_worksheet(seed=42, klasse=2, title=None, section_specs=specs, mix=True, range_=10)
    b = build_worksheet(seed=42, klasse=2, title=None, section_specs=specs, mix=True, range_=10)
    assert a == b


def test_build_worksheet_mix_with_single_section_is_passthrough():
    # mix=True with only one section spec has nothing to mix; output equals mix=False.
    specs = ["plus:count=3"]
    no_mix = build_worksheet(
        seed=42, klasse=2, title=None, section_specs=specs, mix=False, range_=10
    )
    mixed = build_worksheet(seed=42, klasse=2, title=None, section_specs=specs, mix=True, range_=10)
    assert no_mix == mixed
