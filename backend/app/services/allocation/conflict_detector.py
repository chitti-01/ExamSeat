"""Conflict conversion, unresolved rule reporting, and deduplication helper."""

from app.schemas.allocation import (
    AllocationConflictResponse,
    UnresolvedRuleDependencyResponse,
)
from app.services.allocation.types import DetectedConflict


def build_unresolved_rule_conflicts(
    dependencies: list[UnresolvedRuleDependencyResponse],
    *,
    affected_room_ids: tuple[str, ...],
) -> list[DetectedConflict]:
    """Emit structured INFORMATIONAL/MEDIUM conflict notices for unresolved university policies."""
    result: list[DetectedConflict] = []
    for dep in dependencies:
        result.append(
            DetectedConflict(
                conflict_code=f"UNRESOLVED_RULE_{dep.rule_id.replace('-', '_')}",
                severity="INFORMATIONAL",
                rule_id=dep.rule_id,
                message=(
                    f"Provisional run depends on unresolved university rule {dep.rule_id} ({dep.rule_name}): "
                    f"{dep.why_it_matters} Current provisional option: {dep.provisional_value!r}."
                ),
                recommended_resolution=(
                    f"Confirm official institutional decision for {dep.rule_id} in docs/UNIVERSITY_SEATING_RULE_CONFIRMATION.md."
                ),
                affected_room_ids=affected_room_ids,
            )
        )
    return result


def deduplicate_conflicts(conflicts: list[DetectedConflict]) -> list[DetectedConflict]:
    """Deduplicate identical conflict messages deterministically while preserving order."""
    seen: set[tuple[str, str | None, str]] = set()
    unique: list[DetectedConflict] = []
    for item in conflicts:
        key = (item.conflict_code, item.rule_id, item.message)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def conflict_to_schema(c: DetectedConflict) -> AllocationConflictResponse:
    """Convert an in-memory DetectedConflict into its API response schema."""
    return AllocationConflictResponse(
        conflict_code=c.conflict_code,
        severity=c.severity,  # type: ignore[arg-type]
        rule_id=c.rule_id,
        message=c.message,
        recommended_resolution=c.recommended_resolution,
        affected_student_ids=list(c.affected_student_ids),
        affected_room_ids=list(c.affected_room_ids),
        affected_seat_ids=list(c.affected_seat_ids),
        resolution_status=c.resolution_status,  # type: ignore[arg-type]
    )
