"""Immutable audit logging helper for seating allocation operations."""

from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.models.allocation_audit_log import AllocationAuditLog
from app.services.audit_service import record_system_audit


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
    actor_user_id: uuid.UUID | None = None,
    actor_role: str | None = None,
) -> AllocationAuditLog:
    """Append an AllocationAuditLog and mirrored SystemAuditLog entry inside the transaction."""
    actor_name = (performed_by or "administrator").strip() or "administrator"
    log = AllocationAuditLog(
        allocation_id=allocation_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        performed_by=actor_name,
    )
    db.add(log)
    db.flush()

    record_system_audit(
        db,
        actor_user_id=actor_user_id,
        actor_username=actor_name,
        actor_role=actor_role,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id or str(allocation_id),
        old_value=old_value,
        new_value=new_value,
        reason=reason,
    )
    return log
