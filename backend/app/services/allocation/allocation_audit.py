"""Immutable audit logging helper for seating allocation operations."""

from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.models.allocation_audit_log import AllocationAuditLog


def record_audit_event(
    db: Session,
    *,
    allocation_id: uuid.UUID,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    old_value: dict[str, Any] | None = None,
    new_value: dict[str, Any] | None = None,
    reason: str | None = None,
    performed_by: str = "administrator",
) -> AllocationAuditLog:
    """Append an AllocationAuditLog entry inside the active transaction."""
    log = AllocationAuditLog(
        allocation_id=allocation_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        performed_by=(performed_by or "administrator").strip() or "administrator",
    )
    db.add(log)
    db.flush()
    return log
