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
