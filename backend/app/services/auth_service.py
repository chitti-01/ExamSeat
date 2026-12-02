"""Authentication, User Management, RBAC Guardrails, and Audit Service."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import ConflictError, ResourceNotFoundError, UnauthorizedError
from app.core.security import (
    create_access_token,
    hash_password,
    login_rate_limiter,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    BootstrapAdminRequest,
    BootstrapStatusResponse,
    LoginRequest,
    TokenResponse,
    UserCreateRequest,
    UserSummaryResponse,
    UserUpdateRequest,
)
from app.services.audit_service import record_system_audit


class AuthService:
    """Coordinates user authentication, initial provisioning, RBAC user CRUD, and audit logging."""

    def get_bootstrap_status(self, db: Session) -> BootstrapStatusResponse:
        count = int(db.execute(select(func.count(User.id))).scalar_one())
        return BootstrapStatusResponse(needs_bootstrap=count == 0, user_count=count)

    def bootstrap_super_admin(
        self,
        db: Session,
        payload: BootstrapAdminRequest,
        *,
        settings: Settings,
        ip_address: str | None = None,
    ) -> TokenResponse:
        """Create the first SUPER_ADMIN account when no users exist yet."""
        count = int(db.execute(select(func.count(User.id))).scalar_one())
        if count > 0:
            raise ConflictError(
                "Initial SUPER_ADMIN bootstrap is disabled because users already exist.",
                details={"user_count": count},
            )

        try:
            user = User(
                username=payload.username,
                email=payload.email,
                full_name=payload.full_name,
                password_hash=hash_password(payload.password),
                role="SUPER_ADMIN",
                is_active=True,
                token_version=1,
                assigned_room_ids=[],
                last_login_at=datetime.now(timezone.utc),
            )
            db.add(user)
            db.flush()

            record_system_audit(
                db,
                actor=user,
                action="BOOTSTRAP_SUPER_ADMIN",
                entity_type="user",
                entity_id=str(user.id),
                new_value={"username": user.username, "role": user.role},
                reason="Initial system administrator provisioned.",
                ip_address=ip_address,
            )
            token, expires_in = create_access_token(
                user_id=user.id,
                username=user.username,
                role=user.role,
                token_version=user.token_version,
                settings=settings,
            )
            db.commit()
            db.refresh(user)
        except IntegrityError as exc:
            db.rollback()
            raise ConflictError("Initial SUPER_ADMIN bootstrap failed due to conflicting user records.") from exc
        except Exception:
            db.rollback()
            raise

        return TokenResponse(
            access_token=token,
            expires_in_seconds=expires_in,
            user=UserSummaryResponse.model_validate(user),
        )

    def authenticate(
        self,
        db: Session,
        payload: LoginRequest,
        *,
        settings: Settings,
        ip_address: str | None = None,
    ) -> TokenResponse:
        """Verify credentials, enforce sliding-window rate limits, and issue JWT token."""
        identifier = payload.username.strip().lower()
        rate_key = f"{ip_address or 'unknown'}:{identifier}"
        login_rate_limiter.check_allowed(
            rate_key,
            max_attempts=settings.auth_login_rate_limit_attempts,
            window_seconds=settings.auth_login_rate_limit_window_seconds,
        )

        user = db.execute(
            select(User).where(
                or_(User.username == identifier, User.email == identifier)
            )
        ).scalar_one_or_none()

        if user is None or not verify_password(payload.password, user.password_hash):
            login_rate_limiter.record_failure(
                rate_key,
                window_seconds=settings.auth_login_rate_limit_window_seconds,
            )
            record_system_audit(
                db,
                actor_username=identifier,
                actor_role=user.role if user else None,
                action="USER_LOGIN_FAILED",
                entity_type="user",
                entity_id=str(user.id) if user else None,
                reason="Invalid username or password.",
                ip_address=ip_address,
            )
            db.commit()
            raise UnauthorizedError("Invalid username or password.")

        if not user.is_active:
            record_system_audit(
                db,
                actor=user,
                action="USER_LOGIN_BLOCKED_INACTIVE",
                entity_type="user",
                entity_id=str(user.id),
                reason="Deactivated account attempted login.",
                ip_address=ip_address,
            )
            db.commit()
            raise UnauthorizedError("User account is deactivated. Contact SUPER_ADMIN.")

        login_rate_limiter.reset(rate_key)
        user.last_login_at = datetime.now(timezone.utc)
        record_system_audit(
            db,
            actor=user,
            action="USER_LOGIN",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
        token, expires_in = create_access_token(
            user_id=user.id,
            username=user.username,
            role=user.role,
            token_version=user.token_version,
            settings=settings,
        )
        db.commit()
        db.refresh(user)
        return TokenResponse(
            access_token=token,
            expires_in_seconds=expires_in,
            user=UserSummaryResponse.model_validate(user),
        )

    def logout(self, db: Session, user: User, *, ip_address: str | None = None) -> None:
        """Invalidate existing tokens server-side by incrementing token_version."""
        user.token_version += 1
        record_system_audit(
            db,
            actor=user,
            action="USER_LOGOUT",
            entity_type="user",
            entity_id=str(user.id),
            reason="Explicit user sign-out / token revocation.",
            ip_address=ip_address,
        )
        db.commit()

    def list_users(
        self,
        db: Session,
        *,
        search: str | None = None,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> list[UserSummaryResponse]:
        stmt = select(User)
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    User.username.ilike(like),
                    User.full_name.ilike(like),
                    User.email.ilike(like),
                )
            )
        if role:
            stmt = stmt.where(User.role == role)
        if is_active is not None:
            stmt = stmt.where(User.is_active == is_active)

        users = list(db.execute(stmt.order_by(User.created_at.desc())).scalars().all())
        return [UserSummaryResponse.model_validate(u) for u in users]

    def get_user_or_404(self, db: Session, user_id: uuid.UUID) -> User:
        user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
        if user is None:
            raise ResourceNotFoundError(f"User '{user_id}' was not found.", details={"user_id": str(user_id)})
        return user

    def _active_super_admin_count(self, db: Session) -> int:
        return int(
            db.execute(
                select(func.count(User.id)).where(
                    User.role == "SUPER_ADMIN",
                    User.is_active.is_(True),
                )
            ).scalar_one()
        )

    def create_user(
        self,
        db: Session,
        payload: UserCreateRequest,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> UserSummaryResponse:
        existing = db.execute(
            select(User).where(or_(User.username == payload.username, User.email == payload.email))
        ).scalar_one_or_none()
        if existing is not None:
            raise ConflictError("Username or email is already registered.")

        user = User(
            username=payload.username,
            email=payload.email,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(payload.password),
            role=payload.role,
            assigned_room_ids=[str(r) for r in payload.assigned_room_ids],
            is_active=payload.is_active,
        )
        db.add(user)
        db.flush()

        record_system_audit(
            db,
            actor=actor,
            action="USER_CREATED",
            entity_type="user",
            entity_id=str(user.id),
            new_value={
                "username": user.username,
                "role": user.role,
                "assigned_room_ids": user.assigned_room_ids,
            },
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(user)
        return UserSummaryResponse.model_validate(user)

    def update_user(
        self,
        db: Session,
        user_id: uuid.UUID,
        payload: UserUpdateRequest,
        *,
        actor: User,
        ip_address: str | None = None,
    ) -> UserSummaryResponse:
        user = self.get_user_or_404(db, user_id)
        old_snapshot = {
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "assigned_room_ids": user.assigned_room_ids,
        }

        if payload.role is not None and user.role == "SUPER_ADMIN" and payload.role != "SUPER_ADMIN":
            if user.is_active and self._active_super_admin_count(db) <= 1:
                raise ConflictError("Cannot demote the final active SUPER_ADMIN account.")

        if payload.email is not None and payload.email != user.email:
            dup = db.execute(select(User).where(User.email == payload.email, User.id != user.id)).scalar_one_or_none()
            if dup is not None:
                raise ConflictError("Email is already used by another user.")
            user.email = payload.email

        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.role is not None:
            user.role = payload.role
            user.token_version += 1  # Force re-auth on role change
        if payload.assigned_room_ids is not None:
            user.assigned_room_ids = [str(r) for r in payload.assigned_room_ids]
        if payload.password is not None:
            user.password_hash = hash_password(payload.password)
            user.token_version += 1

        db.flush()
        record_system_audit(
            db,
            actor=actor,
            action="USER_ROLE_CHANGED" if payload.role and payload.role != old_snapshot["role"] else "USER_UPDATED",
            entity_type="user",
            entity_id=str(user.id),
            old_value=old_snapshot,
            new_value={
                "email": user.email,
                "full_name": user.full_name,
                "role": user.role,
                "assigned_room_ids": user.assigned_room_ids,
            },
            reason=payload.reason,
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(user)
        return UserSummaryResponse.model_validate(user)

    def set_user_active(
        self,
        db: Session,
        user_id: uuid.UUID,
        *,
        is_active: bool,
        actor: User,
        reason: str | None = None,
        ip_address: str | None = None,
    ) -> UserSummaryResponse:
        user = self.get_user_or_404(db, user_id)
        if not is_active and user.role == "SUPER_ADMIN" and user.is_active:
            if self._active_super_admin_count(db) <= 1:
                raise ConflictError("Cannot deactivate the final active SUPER_ADMIN account.")

        old_active = user.is_active
        user.is_active = is_active
        user.deactivated_at = None if is_active else datetime.now(timezone.utc)
        if not is_active:
            user.token_version += 1
        db.flush()

        record_system_audit(
            db,
            actor=actor,
            action="USER_ACTIVATED" if is_active else "USER_DEACTIVATED",
            entity_type="user",
            entity_id=str(user.id),
            old_value={"is_active": old_active},
            new_value={"is_active": is_active},
            reason=reason,
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(user)
        return UserSummaryResponse.model_validate(user)
