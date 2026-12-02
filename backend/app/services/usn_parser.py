"""Configurable USN parsing service.

Separates university-approved branch mappings from pattern definitions.
The default numeric 10-digit hypothesis (`2082408047` -> branch `208`,
admission year `24` -> `2024`, serial `08047`) is explicitly marked as a
configurable hypothesis and can be overridden via USN_PATTERNS_JSON.
"""

from dataclasses import dataclass
import json
import re

from app.schemas.student_import import UsnParseResult


@dataclass(frozen=True)
class UsnPatternDefinition:
    """Configurable regex pattern describing how a USN encodes branch and admission year."""

    name: str
    regex: str
    description: str
    year_century_base: int = 2000


DEFAULT_USN_PATTERNS: tuple[UsnPatternDefinition, ...] = (
    UsnPatternDefinition(
        name="numeric_hypothesis_3_2_5",
        regex=r"^(?P<branch_code>\d{3})(?P<admission_year>\d{2})(?P<student_serial>\d{5})$",
        description=(
            "Unverified hypothesis for numeric USNs such as 2082408047: "
            "3-digit branch code + 2-digit admission year + 5-digit student serial."
        ),
        year_century_base=2000,
    ),
)


def load_usn_patterns(patterns_json: str | None = None) -> list[UsnPatternDefinition]:
    """Load USN patterns from JSON override or fall back to configurable default hypothesis."""
    if not patterns_json or not patterns_json.strip():
        return list(DEFAULT_USN_PATTERNS)

    raw_items = json.loads(patterns_json)
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("USN_PATTERNS_JSON must be a non-empty JSON array of pattern definitions.")

    patterns: list[UsnPatternDefinition] = []
    for item in raw_items:
        patterns.append(
            UsnPatternDefinition(
                name=str(item["name"]),
                regex=str(item["regex"]),
                description=str(item.get("description", "")),
                year_century_base=int(item.get("year_century_base", 2000)),
            )
        )
    return patterns


def normalize_usn(raw_usn: str) -> str:
    """Normalize USN by removing internal/outer whitespace and uppercasing."""
    return "".join(raw_usn.strip().upper().split())


class UsnParserService:
    """Parses USNs against configurable patterns and known Branch master codes."""

    def __init__(self, patterns: list[UsnPatternDefinition] | None = None) -> None:
        self._patterns = patterns if patterns is not None else list(DEFAULT_USN_PATTERNS)
        self._compiled: list[tuple[UsnPatternDefinition, re.Pattern[str]]] = [
            (pattern, re.compile(pattern.regex)) for pattern in self._patterns
        ]

    def parse(self, raw_usn: str, known_branch_codes: set[str]) -> UsnParseResult:
        """Parse a USN without silently inventing branch or admission year on ambiguity."""
        normalized = normalize_usn(raw_usn)
        warnings: list[str] = []

        if not normalized:
            return UsnParseResult(
                raw_usn=raw_usn,
                normalized_usn="",
                warnings=["USN is empty."],
            )

        matches: list[tuple[UsnPatternDefinition, re.Match[str]]] = []
        for pattern, compiled in self._compiled:
            match = compiled.match(normalized)
            if match:
                matches.append((pattern, match))

        if not matches:
            warnings.append(
                f"USN '{normalized}' did not match any configured USN pattern; "
                "manual branch and admission year confirmation required."
            )
            return UsnParseResult(
                raw_usn=raw_usn,
                normalized_usn=normalized,
                warnings=warnings,
            )

        if len(matches) > 1:
            pattern_names = ", ".join(pattern.name for pattern, _ in matches)
            warnings.append(
                f"USN '{normalized}' matched multiple configured patterns ({pattern_names}); "
                "ambiguous format requires manual branch and admission year verification."
            )
            return UsnParseResult(
                raw_usn=raw_usn,
                normalized_usn=normalized,
                is_ambiguous=True,
                warnings=warnings,
            )

        pattern, match = matches[0]
        groups = match.groupdict()

        raw_branch = groups.get("branch_code")
        branch_code = raw_branch.strip().upper() if raw_branch else None
        raw_year = groups.get("admission_year")
        admission_year: int | None = None
        if raw_year is not None:
            year_int = int(raw_year)
            admission_year = year_int if len(raw_year) >= 4 else pattern.year_century_base + year_int

        student_serial = groups.get("student_serial")

        normalized_known = {code.strip().upper() for code in known_branch_codes}
        branch_recognized = bool(branch_code and branch_code in normalized_known)
        if branch_code and not branch_recognized:
            warnings.append(
                f"Extracted USN branch code '{branch_code}' is not registered in Branch master; "
                "confirm branch manually or add the branch first."
            )

        return UsnParseResult(
            raw_usn=raw_usn,
            normalized_usn=normalized,
            matched_pattern=pattern.name,
            branch_code=branch_code,
            admission_year=admission_year,
            student_serial=student_serial,
            branch_recognized=branch_recognized,
            is_ambiguous=False,
            warnings=warnings,
        )
