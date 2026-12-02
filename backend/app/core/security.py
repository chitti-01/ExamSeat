"""Cryptographic password hashing, HS256 JWT authentication, rate limiting, and RBAC dependencies."""

from base64 import urlsafe_b64decode, urlsafe_b64encode
from collections import defaultdict, deque
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import secrets
import threading
import time
from typing import Annotated, Any
import uuid

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, TooManyRequestsError, UnauthorizedError
from app.models.user import User

ALL_ROLES: tuple[str, ...] = (
    "SUPER_ADMIN",
    "EXAM_CONTROLLER",
    "ADMIN",
    "INVIGILATOR",
    "VIEWER",
)

bearer_scheme = HTTPBearer(auto_error=False)


# ------------------------------------------------------------------ #
# Password Hashing (scrypt + constant-time verification)
# ------------------------------------------------------------------ #


def hash_password(password: str) -> str:
    """Hash a plaintext password using salted scrypt parameters."""
    salt = secrets.token_bytes(16)
    n, r, p = 16384, 8, 1
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${urlsafe_b64encode(salt).decode()}${urlsafe_b64encode(derived).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored scrypt hash in constant time."""
    try:
        scheme, n_str, r_str, p_str, salt_b64, dk_b64 = stored_hash.split("$", 5)
        if scheme != "scrypt":
            return False
        salt = urlsafe_b64decode(salt_b64.encode())
        expected = urlsafe_b64decode(dk_b64.encode())
        candidate = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_str),
            r=int(r_str),
            p=int(p_str),
            dklen=len(expected),
        )
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


# ------------------------------------------------------------------ #
# RFC 7519 HS256 JWT Tokens
# ------------------------------------------------------------------ #


def _b64url_encode(data: bytes) -> str:
    return urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return urlsafe_b64decode((segment + padding).encode("ascii"))


def create_access_token(
    *,
    user_id: uuid.UUID,
    username: str,
    role: str,
    token_version: int,
    settings: Settings,
) -> tuple[str, int]:
    """Create a signed HS256 JWT access token and return `(token, expires_in_seconds)`."""
    now = datetime.now(timezone.utc)
    expires_seconds = max(60, int(settings.auth_access_token_expire_minutes) * 60)
    exp = now + timedelta(seconds=expires_seconds)

    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "ver": token_version,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": str(uuid.uuid4()),
    }

    header_seg = _b64url_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    payload_seg = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{header_seg}.{payload_seg}".encode("ascii")
    sig = hmac.new(settings.resolved_auth_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_seg}.{payload_seg}.{_b64url_encode(sig)}", expires_seconds


def decode_access_token(token: str, settings: Settings) -> dict[str, Any]:
    """Verify JWT signature and expiration, returning claims dict or raising UnauthorizedError."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise UnauthorizedError("Malformed authentication token.")
        header_seg, payload_seg, sig_seg = parts
        header = json.loads(_b64url_decode(header_seg).decode("utf-8"))
        if header.get("alg") != "HS256":
            raise UnauthorizedError("Unsupported token algorithm.")
        signing_input = f"{header_seg}.{payload_seg}".encode("ascii")
        expected_sig = hmac.new(
            settings.resolved_auth_secret.encode("utf-8"),
            signing_input,
            hashlib.sha256,
        ).digest()
        provided_sig = _b64url_decode(sig_seg)
        if not hmac.compare_digest(provided_sig, expected_sig):
            raise UnauthorizedError("Invalid authentication token signature.")
        claims = json.loads(_b64url_decode(payload_seg).decode("utf-8"))
        exp = int(claims.get("exp", 0))
        if int(datetime.now(timezone.utc).timestamp()) >= exp:
            raise UnauthorizedError("Authentication token has expired.")
        return claims
    except UnauthorizedError:
        raise
    except Exception as exc:
        raise UnauthorizedError("Invalid authentication credentials.") from exc


# ------------------------------------------------------------------ #
# In-memory Sliding-Window Login Rate Limiter
# ------------------------------------------------------------------ #


class LoginRateLimiter:
    """Thread-safe sliding window limiter to mitigate brute-force login attempts."""

    def __init__(self) -> None:
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_allowed(self, key: str, *, max_attempts: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - max(1, window_seconds)
        with self._lock:
            q = self._attempts[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max(1, max_attempts):
                raise TooManyRequestsError(
                    "Too many failed login attempts. Please retry later.",
                    details={"retry_after_seconds": window_seconds},
                )

    def record_failure(self, key: str, *, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - max(1, window_seconds)
        with self._lock:
            q = self._attempts[key]
            while q and q[0] < cutoff:
                q.popleft()
            q.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


login_rate_limiter = LoginRateLimiter()


# ------------------------------------------------------------------ #
# FastAPI Authentication & RBAC Dependencies
# ------------------------------------------------------------------ #


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    """Resolve and validate authenticated User from Bearer JWT + active status + token_version."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise UnauthorizedError("Authentication required. Provide a valid Bearer token.")

    claims = decode_access_token(credentials.credentials, settings)
    try:
        user_id = uuid.UUID(str(claims.get("sub")))
        token_ver = int(claims.get("ver", 0))
    except Exception as exc:
        raise UnauthorizedError("Invalid authentication token subject.") from exc

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError("User account is inactive or does not exist.")
    if user.token_version != token_ver:
        raise UnauthorizedError("Session token has been revoked. Please sign in again.")
    return user


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Return FastAPI dependency enforcing role membership on the backend."""
    role_set = set(allowed_roles)

    def _checker(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        if role_set and current_user.role not in role_set:
            raise ForbiddenError(
                f"Role '{current_user.role}' is not authorized to perform this operation.",
                details={"required_roles": sorted(role_set), "actual_role": current_user.role},
            )
        return current_user

    return _checker


def require_method_roles(
    *,
    read_roles: tuple[str, ...] = ("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "VIEWER"),
    write_roles: tuple[str, ...] = ("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
) -> Callable[..., User]:
    """Enforce distinct read vs. write RBAC roles at APIRouter level based on HTTP method."""
    read_set = set(read_roles)
    write_set = set(write_roles)

    def _checker(
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        target = read_set if request.method.upper() in ("GET", "HEAD", "OPTIONS") else write_set
        if current_user.role not in target:
            raise ForbiddenError(
                f"Role '{current_user.role}' is not authorized for {request.method} on this resource.",
                details={"required_roles": sorted(target), "actual_role": current_user.role},
            )
        return current_user

    return _checker
