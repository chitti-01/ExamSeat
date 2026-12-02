# ExamSeat — USN Format Specification

## 1. Design Principle

ExamSeat **never hardcodes university branch codes or rigid single-format USN assumptions** in business logic. Instead:

1. **Branch Codes** live in the database (`branches` table) and are managed dynamically via `/api/v1/branches` and the UI Branch Manager.
2. **USN Regex Patterns** are modeled as configurable `UsnPatternDefinition` rules in `backend/app/services/usn_parser.py` and can be overridden at runtime via the `USN_PATTERNS_JSON` environment variable.

---

## 2. Confirmed Requirements vs. Hypothesis

| Aspect | Classification | Details |
| --- | --- | --- |
| USNs encode branch and admission-year metadata | **Confirmed** | Subject to university-approved mapping and format confirmation. |
| Normalization (trim + uppercase + strip whitespace) | **Confirmed** | All stored USNs are normalized (`" 2082408047 "` -> `"2082408047"`). |
| Never silently guess on unknown/ambiguous formats | **Confirmed** | Unknown branch codes, unrecognized formats, and multi-pattern overlaps emit explicit warnings and require manual confirmation. |
| Example `2082408047` -> Branch `208`, Year `24` (`2024`), Serial `08047` | **Hypothesis (Configurable)** | Default pattern `numeric_hypothesis_3_2_5` represents this working hypothesis until formally confirmed by the university. |

---

## 3. Default Configurable Pattern (`numeric_hypothesis_3_2_5`)

```regex
^(?P<branch_code>\d{3})(?P<admission_year>\d{2})(?P<student_serial>\d{5})$
```

Example trace for `2082408047`:
- `branch_code`: `"208"` (validated against active/registered rows in `branches.code`)
- `admission_year`: `2000 + 24` = `2024`
- `student_serial`: `"08047"`

---

## 4. Ambiguity, Unknown Branch & Overriding Rules

`UsnParserService.parse(raw_usn, known_branch_codes)` enforces four deterministic outcomes:

1. **Zero patterns match**: Returns `branch_code = None`, `admission_year = None`, and a warning that manual branch & admission-year confirmation is required.
2. **Multiple patterns match (`is_ambiguous = True`)**: Refuses to pick a winner silently; sets `branch_code = None`, `admission_year = None`, and emits an ambiguity warning.
3. **Single pattern matches, branch code not in `branches` table (`branch_recognized = False`)**: Extracts `branch_code` and `admission_year` for visibility, sets `branch_recognized = False`, and emits a warning so the import workflow blocks silent creation until the branch is registered or manually mapped.
4. **Single pattern matches, branch code exists**: Sets `branch_recognized = True` with zero warnings.

### Customizing Patterns via `USN_PATTERNS_JSON`

Set `USN_PATTERNS_JSON` in `.env` as a JSON array of pattern objects with named capture groups `branch_code`, `admission_year`, and optional `student_serial`:

```json
[
  {
    "name": "numeric_hypothesis_3_2_5",
    "regex": "^(?P<branch_code>\\d{3})(?P<admission_year>\\d{2})(?P<student_serial>\\d{5})$",
    "description": "Default 10-digit numeric hypothesis",
    "year_century_base": 2000
  }
]
```
