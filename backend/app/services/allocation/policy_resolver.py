"""Central allocation policy governance catalog and deterministic snapshot resolver."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.models.allocation_policy import AllocationPolicyRule
from app.schemas.allocation import (
    AllocationType,
    ProvisionalPolicyOptions,
    UnresolvedRuleDependencyResponse,
)

PROVISIONAL_DISCLAIMER = "PROVISIONAL — UNIVERSITY RULES NOT FULLY CONFIRMED"

DEFAULT_POLICY_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "rule_id": "R-01",
        "rule_name": "Three-Seater Bench Pattern (Senior - Junior - Senior)",
        "classification": "CONFIRMED",
        "configured_value": {"seat_count": 3, "pattern": ["Senior", "Junior", "Senior"]},
        "description": "Physical three-seater bench layout supports Senior - Junior - Senior seat positions.",
        "confirmation_status": "confirmed",
        "source_or_justification": "Confirmed physical bench requirement in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "R-02",
        "rule_name": "Two-Seater Bench Pattern (Junior - Senior)",
        "classification": "CONFIRMED",
        "configured_value": {"seat_count": 2, "pattern": ["Junior", "Senior"]},
        "description": "Physical two-seater bench layout supports Junior - Senior seat positions.",
        "confirmation_status": "confirmed",
        "source_or_justification": "Confirmed physical bench requirement in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "R-03",
        "rule_name": "Backend-Derived Active Seat Capacity",
        "classification": "CONFIRMED",
        "configured_value": {"source": "active_bench_seat_positions"},
        "description": "Room seating capacity is strictly derived from active SeatPositions on active Benches in active Rooms.",
        "confirmation_status": "confirmed",
        "source_or_justification": "Implemented in RoomCapacityService and confirmed in Phase 3A.",
        "is_active": True,
    },
    {
        "rule_id": "R-04",
        "rule_name": "Separate Regular and Elective Workflows",
        "classification": "CONFIRMED",
        "configured_value": {"separate_workflows": True},
        "description": "Regular and elective subject allocations run through dedicated deterministic allocators.",
        "confirmation_status": "confirmed",
        "source_or_justification": "Confirmed separation in docs/ALLOCATION_RULES.md and Subject.category.",
        "is_active": True,
    },
    {
        "rule_id": "R-05",
        "rule_name": "Decoupled Master and Eligibility Verification",
        "classification": "CONFIRMED",
        "configured_value": {"require_master_and_eligibility": True},
        "description": "Only validated eligible students with active master records may be assigned seats.",
        "confirmation_status": "confirmed",
        "source_or_justification": "Confirmed in Phase 2 and Phase 3B eligibility architecture.",
        "is_active": True,
    },
    {
        "rule_id": "R-06",
        "rule_name": "Elective Group Room Preference",
        "classification": "CONFIGURABLE",
        "configured_value": {"default_grouping_policy": "same_room_preferred"},
        "description": "Elective groups prefer placing members within the same room without silent cross-group mixing.",
        "confirmation_status": "confirmed",
        "source_or_justification": "Configured via ElectiveGroup.grouping_policy in Phase 3B.",
        "is_active": True,
    },
    {
        "rule_id": "V-01",
        "rule_name": "USN Format and Lateral-Entry Pattern",
        "classification": "UNRESOLVED",
        "configured_value": {"parser_configurable": True, "sample_usn": "2082408047"},
        "description": "Confirm whether all UG/PG/lateral-entry USNs follow the 10-digit pattern or need additional rules.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Inferred 10-digit layout (208|24|08047); requires university confirmation (V-01).",
        "is_active": True,
    },
    {
        "rule_id": "V-02",
        "rule_name": "Senior vs. Junior Cohort Definition",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": "neutral_no_role"},
        "description": "Defines how Senior and Junior roles are assigned when 3+ semesters or backlogs share a session.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-02 in docs/ALLOCATION_RULES.md; defaults to neutral role assignment.",
        "is_active": True,
    },
    {
        "rule_id": "V-03",
        "rule_name": "Same-Branch / Same-Subject Adjacency on Three-Seater",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": "avoid_same_branch"},
        "description": "Clarifies whether outer Senior seats on a 3-seater bench must differ in branch or subject.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-03 in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "V-04",
        "rule_name": "Two-Seater Left/Right Orientation",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": "neutral"},
        "description": "Defines whether Junior - Senior orientation is measured from the invigilator desk or student perspective.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-04 in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "V-05",
        "rule_name": "Elective Overflow Handling",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": "report_conflict"},
        "description": "Defines whether overflowing elective groups fail with conflict or split across rooms/blocks.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-05; ElectiveGroup defaults safely to report_conflict.",
        "is_active": True,
    },
    {
        "rule_id": "V-06",
        "rule_name": "Multiple Electives per Room",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": False},
        "description": "Clarifies whether a second elective cohort may share remaining seats in a partially filled room.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-06; defaults to one elective cohort per room.",
        "is_active": True,
    },
    {
        "rule_id": "V-07",
        "rule_name": "Bench Traversal and Printed Seat Order",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": "row_major"},
        "description": "Defines row-major, column-major, or serpentine bench traversal and official seat numbering order.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-07 in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "V-08",
        "rule_name": "Odd Cohort Counts and Partial Benches",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": "fill_active_seats"},
        "description": "Defines seat-filling rules when one cohort finishes early or benches have disabled individual seats.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-08 in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "V-09",
        "rule_name": "Accessible / Reserved Seating",
        "classification": "UNRESOLVED",
        "configured_value": {"default_provisional": []},
        "description": "Defines ground-floor or front-row seat reservation policy for special accommodations.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-09 in docs/ALLOCATION_RULES.md.",
        "is_active": True,
    },
    {
        "rule_id": "V-10",
        "rule_name": "Official Excel and PDF Templates",
        "classification": "UNRESOLVED",
        "configured_value": None,
        "description": "Defines institutional headers, signature blocks, columns, and pagination for official exports.",
        "confirmation_status": "pending_university_review",
        "source_or_justification": "Unresolved policy V-10; scheduled for Phase 5 export implementation.",
        "is_active": True,
    },
)

UNRESOLVED_RULE_REASONS: dict[str, str] = {
    "V-02": "Determining which branch/semester acts as Senior vs. Junior depends on university backlog & multi-semester policy.",
    "V-03": "Same-branch/same-subject adjacency limits on 3-seater outer seats affect anti-malpractice spacing.",
    "V-04": "Left-to-right orientation of Junior - Senior on 2-seater benches depends on invigilator vs. student reference perspective.",
    "V-05": "Overflowing elective cohorts either report a hard conflict or split across rooms only when authorized by the university.",
    "V-06": "Co-locating multiple elective groups inside one room requires university permission.",
    "V-07": "Row-major, column-major, or serpentine bench traversal determines printed seating sequence.",
    "V-08": "Filling seats on partially disabled benches or after one cohort runs out requires explicit institutional policy.",
    "V-09": "Reserved seats for special accommodations must follow confirmed university ground-floor/front-row policy.",
}


def ensure_default_policies(db: Session) -> list[AllocationPolicyRule]:
    """Idempotently seed all governance rules R-01..R-06 and V-01..V-10."""
    existing = {
        rule.rule_id: rule
        for rule in db.execute(select(AllocationPolicyRule)).scalars().all()
    }
    created_any = False
    for entry in DEFAULT_POLICY_CATALOG:
        if entry["rule_id"] not in existing:
            rule = AllocationPolicyRule(**entry)
            db.add(rule)
            existing[entry["rule_id"]] = rule
            created_any = True
    if created_any:
        db.flush()

    return sorted(existing.values(), key=lambda item: item.rule_id)


def list_policy_rules(db: Session) -> list[AllocationPolicyRule]:
    """Return ordered list of all policy governance rules."""
    rules = ensure_default_policies(db)
    return rules


def update_policy_rule(
    db: Session,
    rule_id: str,
    *,
    configured_value: Any = None,
    is_active: bool | None = None,
    has_configured_value: bool = False,
) -> AllocationPolicyRule:
    """Update configurable fields on a policy rule while protecting UNRESOLVED governance."""
    ensure_default_policies(db)
    rule = db.execute(
        select(AllocationPolicyRule).where(AllocationPolicyRule.rule_id == rule_id.strip().upper())
    ).scalar_one_or_none()
    if rule is None:
        raise ResourceNotFoundError(
            f"Allocation policy rule '{rule_id}' was not found.",
            details={"rule_id": rule_id},
        )
    if has_configured_value:
        if rule.classification == "CONFIRMED":
            raise BadRequestError(
                f"Confirmed university policy '{rule.rule_id}' cannot be modified via provisional settings.",
                details={"rule_id": rule.rule_id},
            )
        rule.configured_value = configured_value
    if is_active is not None:
        if rule.rule_id.startswith("V-") and not is_active:
            raise BadRequestError(
                f"Unresolved rule '{rule.rule_id}' cannot be disabled until reviewed by the university.",
                details={"rule_id": rule.rule_id},
            )
        rule.is_active = is_active
    db.flush()
    db.refresh(rule)
    return rule


def resolve_policy_context(
    db: Session,
    allocation_type: AllocationType,
    options: ProvisionalPolicyOptions,
    *,
    has_three_seater: bool = True,
    has_two_seater: bool = True,
    has_partial_benches: bool = False,
    total_candidates: int = 0,
    total_rooms: int = 0,
    total_benches: int = 0,
) -> tuple[dict[str, Any], list[UnresolvedRuleDependencyResponse], bool, str | None]:
    """Build deterministic policy snapshot and list unresolved university rule dependencies."""
    rules = ensure_default_policies(db)
    rule_map = {rule.rule_id: rule for rule in rules}

    applicable_rule_ids: list[str] = ["V-07"]
    if has_partial_benches or options.partial_bench_policy != "fill_active_seats":
        applicable_rule_ids.append("V-08")
    if options.reserved_seat_ids:
        applicable_rule_ids.append("V-09")

    if allocation_type in ("regular", "combined"):
        applicable_rule_ids.append("V-02")
        if has_three_seater:
            applicable_rule_ids.append("V-03")
        if has_two_seater:
            applicable_rule_ids.append("V-04")
        if "V-08" not in applicable_rule_ids:
            applicable_rule_ids.append("V-08")

    if allocation_type in ("elective", "combined"):
        applicable_rule_ids.extend(["V-05", "V-06"])

    option_values: dict[str, Any] = {
        "V-02": options.senior_junior_rule,
        "V-03": options.same_branch_adjacency_policy,
        "V-04": options.two_seater_orientation,
        "V-05": options.elective_overflow_policy or "report_conflict",
        "V-06": options.allow_multiple_electives_per_room,
        "V-07": options.traversal_order,
        "V-08": options.partial_bench_policy,
        "V-09": [str(seat_id) for seat_id in options.reserved_seat_ids],
    }

    dependencies: list[UnresolvedRuleDependencyResponse] = []
    seen_ids: set[str] = set()
    for r_id in applicable_rule_ids:
        if r_id in seen_ids:
            continue
        seen_ids.add(r_id)
        rule = rule_map.get(r_id)
        if rule is None or rule.classification != "UNRESOLVED":
            continue
        dependencies.append(
            UnresolvedRuleDependencyResponse(
                rule_id=rule.rule_id,
                rule_name=rule.rule_name,
                classification=rule.classification,  # type: ignore[arg-type]
                provisional_value=option_values.get(rule.rule_id, rule.configured_value),
                why_it_matters=UNRESOLVED_RULE_REASONS.get(rule.rule_id, rule.description),
                affected_student_count=total_candidates,
                affected_room_count=total_rooms,
                affected_bench_count=total_benches,
            )
        )

    is_provisional = len(dependencies) > 0
    provisional_label = PROVISIONAL_DISCLAIMER if is_provisional else None

    policy_snapshot: dict[str, Any] = {
        "allocation_type": allocation_type,
        "is_provisional": is_provisional,
        "provisional_label": provisional_label,
        "provisional_options": {
            "senior_junior_rule": options.senior_junior_rule,
            "same_branch_adjacency_policy": options.same_branch_adjacency_policy,
            "two_seater_orientation": options.two_seater_orientation,
            "elective_overflow_policy": options.elective_overflow_policy,
            "allow_multiple_electives_per_room": options.allow_multiple_electives_per_room,
            "traversal_order": options.traversal_order,
            "partial_bench_policy": options.partial_bench_policy,
            "reserved_seat_ids": [str(seat_id) for seat_id in sorted(options.reserved_seat_ids, key=str)],
        },
        "unresolved_rule_ids": [dep.rule_id for dep in dependencies],
        "rule_catalog_status": {
            r.rule_id: {
                "classification": r.classification,
                "confirmation_status": r.confirmation_status,
                "configured_value": r.configured_value,
            }
            for r in rules
        },
    }

    return policy_snapshot, dependencies, is_provisional, provisional_label
