"""Top-level API v1 router registration."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    allocations,
    auth,
    benches,
    blocks,
    branches,
    dashboard,
    elective_groups,
    eligibilities,
    examination_imports,
    examinations,
    health,
    reports,
    rooms,
    student_imports,
    students,
    subjects,
    users,
)
from app.core.config import get_settings

settings = get_settings()

api_v1_router = APIRouter(prefix=settings.api_v1_prefix)
api_v1_router.include_router(health.router)
api_v1_router.include_router(dashboard.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.users_router)
api_v1_router.include_router(users.audit_router)
api_v1_router.include_router(branches.router)
api_v1_router.include_router(students.router)
api_v1_router.include_router(student_imports.router)
api_v1_router.include_router(blocks.router)
api_v1_router.include_router(rooms.router)
api_v1_router.include_router(benches.router)
api_v1_router.include_router(examinations.router)
api_v1_router.include_router(examinations.sessions_router)
api_v1_router.include_router(examinations.mappings_router)
api_v1_router.include_router(subjects.router)
api_v1_router.include_router(eligibilities.router)
api_v1_router.include_router(elective_groups.router)
api_v1_router.include_router(examination_imports.router)
api_v1_router.include_router(allocations.router)
api_v1_router.include_router(allocations.policy_router)
api_v1_router.include_router(reports.router)
