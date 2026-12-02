"""Individual Bench REST endpoints under /api/v1/benches."""

from typing import Annotated
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_method_roles
from app.schemas.room import BenchDeleteResponse, BenchMutationResponse, BenchUpdateInput
from app.services.bench_service import BenchService

router = APIRouter(
    prefix="/benches",
    tags=["Benches"],
    dependencies=[
        Depends(
            require_method_roles(
                read_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN", "INVIGILATOR", "VIEWER"),
                write_roles=("SUPER_ADMIN", "EXAM_CONTROLLER", "ADMIN"),
            )
        )
    ],
)


def get_bench_service() -> BenchService:
    """Dependency returning BenchService."""
    return BenchService()


@router.put("/{bench_id}", response_model=BenchMutationResponse, summary="Update an individual bench and its seats")
def update_bench(
    bench_id: uuid.UUID,
    payload: BenchUpdateInput,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BenchService, Depends(get_bench_service)],
) -> BenchMutationResponse:
    return service.update_bench(session, bench_id, payload)


@router.delete("/{bench_id}", response_model=BenchDeleteResponse, summary="Remove a bench from a room")
def delete_bench(
    bench_id: uuid.UUID,
    session: Annotated[Session, Depends(get_db)],
    service: Annotated[BenchService, Depends(get_bench_service)],
) -> BenchDeleteResponse:
    return service.delete_bench(session, bench_id)
