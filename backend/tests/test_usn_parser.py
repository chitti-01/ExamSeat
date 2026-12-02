"""Tests for configurable USN parsing service."""

import json

from app.services.usn_parser import UsnParserService, load_usn_patterns


def test_usn_parser_hypothesis_example_2082408047() -> None:
    parser = UsnParserService()
    result = parser.parse(" 2082408047 ", known_branch_codes={"208", "209"})

    assert result.normalized_usn == "2082408047"
    assert result.matched_pattern == "numeric_hypothesis_3_2_5"
    assert result.branch_code == "208"
    assert result.admission_year == 2024
    assert result.student_serial == "08047"
    assert result.branch_recognized is True
    assert result.is_ambiguous is False
    assert result.warnings == []


def test_usn_parser_flags_unknown_branch_code() -> None:
    parser = UsnParserService()
    result = parser.parse("9992401234", known_branch_codes={"208"})

    assert result.branch_code == "999"
    assert result.admission_year == 2024
    assert result.branch_recognized is False
    assert len(result.warnings) == 1
    assert "999" in result.warnings[0]


def test_usn_parser_flags_unrecognized_and_ambiguous_formats() -> None:
    parser = UsnParserService()
    unrecognized = parser.parse("ABC-123", known_branch_codes={"208"})
    assert unrecognized.branch_code is None
    assert unrecognized.admission_year is None
    assert len(unrecognized.warnings) == 1

    overlapping_json = json.dumps(
        [
            {
                "name": "pattern_a",
                "regex": r"^(?P<branch_code>\d{3})(?P<admission_year>\d{2})(?P<student_serial>\d{5})$",
            },
            {
                "name": "pattern_b",
                "regex": r"^(?P<branch_code>\d{2})(?P<admission_year>\d{3})(?P<student_serial>\d{5})$",
            },
        ]
    )
    ambiguous_parser = UsnParserService(load_usn_patterns(overlapping_json))
    ambiguous = ambiguous_parser.parse("2082408047", known_branch_codes={"208"})
    assert ambiguous.is_ambiguous is True
    assert ambiguous.branch_code is None
    assert ambiguous.admission_year is None
    assert "ambiguous" in ambiguous.warnings[0].lower()
