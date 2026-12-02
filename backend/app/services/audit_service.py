"""Centralized System Audit Logging helper and paginated query service."""

from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.system_audit_log import SystemAuditLog
from app.models.user import User


def record_system_audit(
    db: Session,
    *,
    actor: User | None = None,
    actor_user_id: uuid.UUID | None = None,
    actor_username: str | None = None,
    actor_role: str | None = None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    old_value: dict[str, Any] | None = None,
    new_value: dict[str, Any] | None = None,
    reason: str | None = None,
    ip_address: str | None = None,
) -> SystemAuditLog:
    """Append an immutable SystemAuditLog record inside the current DB transaction."""
    resolved_user_id = actor.id if actor is not None else actor_user_id
    resolved_username = (
        actor.username if actor is not None else (actor_username or "system")
    )
    resolved_role = actor.role if actor is not None else actor_role
    log = SystemAuditLog(
        actor_user_id=resolved_user_id,
        actor_username=resolved_username[:120],
        actor_role=resolved_role,
        action=action[:64],
        entity_type=entity_type[:64],
        entity_id=(entity_id[:64] if entity_id else None),
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        ip_address=ip_address[:64] if ip_address else None,
    )
    db.add(log)
    db.flush()
    return log


def list_system_audit_logs(
    db: Session,
    *,
    action: str | None = None,
    entity_type: str | None = None,
    actor_user_id: uuid.UUID | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[SystemAuditLog], int]:
    """Return paginated immutable SystemAuditLog records newest first."""
    stmt = select(SystemAuditLog)
    count_stmt = select(func.count(SystemAuditLog.id))

    if action:
        stmt = stmt.where(SystemAuditLog.action == action.strip())
        count_stmt = count_stmt.where(SystemAuditLog.action == action.strip())
    if entity_type:
        stmt = stmt.where(SystemAuditLog.entity_type == entity_type.strip())
        count_stmt = count_stmt.where(SystemAuditLog.entity_type == entity_type.strip())
    if actor_user_id is not None:
        stmt = stmt.where(SystemAuditLog.actor_user_id == actor_user_id)
        count_stmt = count_stmt.where(SystemAuditLog.actor_user_id == actor_user_id)

    total = int(db.execute(count_stmt).scalar_one())
    items = list(
        db.execute(
            stmt.order_by(SystemAuditLog.created_at.desc(), SystemAuditLog.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return items, total
