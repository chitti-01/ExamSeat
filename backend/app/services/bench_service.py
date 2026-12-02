"""Business service for individual Bench updates and safe deletion."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ResourceNotFoundError
from app.models.bench import Bench
from app.repositories.bench_repository import BenchRepository
from app.schemas.room import (
    BenchDeleteResponse,
    BenchMutationResponse,
    BenchUpdateInput,
)
from app.services.room_capacity_service import (
    bench_to_response,
    build_seat_positions_for_bench,
    calculate_room_capacity,
    get_bench_type_spec,
)


class BenchService:
    """Manages individual bench edits, bench type transitions, seat toggles, and safe deletes."""

    def __init__(self, bench_repo: BenchRepository | None = None) -> None:
        self._bench_repo = bench_repo or BenchRepository()

    def _get_bench_or_404(self, session: Session, bench_id: uuid.UUID) -> Bench:
        bench = self._bench_repo.get_by_id(session, bench_id)
        if bench is None:
            raise ResourceNotFoundError(
                f"Bench '{bench_id}' was not found.",
                details={"bench_id": str(bench_id)},
            )
        return bench

    def _ensure_bench_not_referenced_in_exams(self, _session: Session, _bench: Bench) -> None:
        """Safety hook for future Phases 3B/4: block hard delete if seating assignments exist."""
        # No exam assignment tables exist in Phase 3A yet; FK/audit check plugs in here.
        return

    def update_bench(
        self,
        session: Session,
        bench_id: uuid.UUID,
        payload: BenchUpdateInput,
    ) -> BenchMutationResponse:
        bench = self._get_bench_or_404(session, bench_id)

        target_number = payload.bench_number if payload.bench_number is not None else bench.bench_number
        target_row = payload.row_number if payload.row_number is not None else bench.row_number
        target_col = payload.column_number if payload.column_number is not None else bench.column_number

        if target_number != bench.bench_number:
            dup_num = self._bench_repo.get_by_room_and_number(session, bench.room_id, target_number)
            if dup_num is not None and dup_num.id != bench.id:
                raise ConflictError(
                    f"Bench '{target_number}' already exists in this room.",
                    details={"bench_number": target_number},
                )

        if target_row != bench.row_number or target_col != bench.column_number:
            dup_pos = self._bench_repo.get_by_room_and_position(
                session, bench.room_id, target_row, target_col
            )
            if dup_pos is not None and dup_pos.id != bench.id:
                raise ConflictError(
                    f"Grid position Row {target_row}, Column {target_col} is already occupied.",
                    details={"row_number": target_row, "column_number": target_col},
                )

        target_type = payload.bench_type if payload.bench_type is not None else bench.bench_type
        spec = get_bench_type_spec(target_type)

        bench.bench_number = target_number
        bench.row_number = target_row
        bench.column_number = target_col
        bench.bench_type = spec.bench_type
        bench.seat_count = spec.seat_count
        if payload.is_active is not None:
            bench.is_active = payload.is_active
        if "notes" in payload.model_fields_set:
            bench.notes = payload.notes

        if payload.seat_positions is not None:
            new_positions = build_seat_positions_for_bench(
                target_number,
                spec.bench_type,
                payload.seat_positions,
            )
            bench.seat_positions.clear()
            session.flush()
            bench.seat_positions.extend(new_positions)
        elif payload.bench_type is not None and len(bench.seat_positions) != spec.seat_count:
            new_positions = build_seat_positions_for_bench(target_number, spec.bench_type, None)
            bench.seat_positions.clear()
            session.flush()
            bench.seat_positions.extend(new_positions)

        try:
            updated = self._bench_repo.update(session, bench)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError("Bench update violates room uniqueness constraints.") from exc

        benches = self._bench_repo.list_by_room_id(session, updated.room_id)
        capacity = calculate_room_capacity(updated.room_id, benches)
        return BenchMutationResponse(bench=bench_to_response(updated), capacity=capacity)

    def delete_bench(self, session: Session, bench_id: uuid.UUID) -> BenchDeleteResponse:
        bench = self._get_bench_or_404(session, bench_id)
        self._ensure_bench_not_referenced_in_exams(session, bench)
        room_id = bench.room_id

        try:
            self._bench_repo.delete(session, bench)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise ConflictError(
                "Bench cannot be deleted because it has historical examination references.",
                details={"bench_id": str(bench_id)},
            ) from exc

        benches = self._bench_repo.list_by_room_id(session, room_id)
        capacity = calculate_room_capacity(room_id, benches)
        return BenchDeleteResponse(
            deleted_bench_id=bench_id,
            room_id=room_id,
            capacity=capacity,
        )
