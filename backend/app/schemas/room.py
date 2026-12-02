"""Pydantic schemas for Room, Bench, SeatPosition, Layout, and Capacity."""

from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.block import BlockSummary


def _clean_required(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        raise ValueError("Field cannot be blank.")
    return cleaned


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    return cleaned or None


class SeatPositionInput(BaseModel):
    """Input payload describing an individual physical seat on a bench."""

    position_index: int = Field(..., ge=1, le=10)
    position_label: str | None = Field(default=None, min_length=1, max_length=32)
    seat_number: str | None = Field(default=None, min_length=1, max_length=64)
    is_active: bool = True

    @field_validator("position_label", "seat_number")
    @classmethod
    def clean_optional_str(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class SeatPositionResponse(BaseModel):
    """Response representation of an individual physical seat position."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    bench_id: uuid.UUID
    position_index: int
    position_label: str
    seat_number: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class BenchCreateInput(BaseModel):
    """Payload to add a single physical bench to a room."""

    bench_number: str = Field(..., min_length=1, max_length=32)
    bench_type: str = Field(..., min_length=1, max_length=32)
    row_number: int = Field(..., ge=1, le=100)
    column_number: int = Field(..., ge=1, le=100)
    is_active: bool = True
    notes: str | None = Field(default=None, max_length=1000)
    seat_positions: list[SeatPositionInput] | None = None

    @field_validator("bench_number")
    @classmethod
    def normalize_bench_number(cls, value: str) -> str:
        cleaned = "".join(value.strip().upper().split())
        if not cleaned:
            raise ValueError("Bench number cannot be blank.")
        return cleaned

    @field_validator("bench_type")
    @classmethod
    def normalize_bench_type(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class BenchUpdateInput(BaseModel):
    """Payload to update an individual physical bench and its seat positions."""

    bench_number: str | None = Field(default=None, min_length=1, max_length=32)
    bench_type: str | None = Field(default=None, min_length=1, max_length=32)
    row_number: int | None = Field(default=None, ge=1, le=100)
    column_number: int | None = Field(default=None, ge=1, le=100)
    is_active: bool | None = None
    notes: str | None = Field(default=None, max_length=1000)
    seat_positions: list[SeatPositionInput] | None = None

    @field_validator("bench_number")
    @classmethod
    def normalize_bench_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = "".join(value.strip().upper().split())
        if not cleaned:
            raise ValueError("Bench number cannot be blank.")
        return cleaned

    @field_validator("bench_type")
    @classmethod
    def normalize_bench_type(cls, value: str | None) -> str | None:
        return value.strip().lower() if value is not None else None

    @field_validator("notes")
    @classmethod
    def clean_notes(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class BenchLayoutItemInput(BenchCreateInput):
    """Single bench definition inside a full room layout save request."""


class BenchResponse(BaseModel):
    """Full Bench representation with ordered physical SeatPositions."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    room_id: uuid.UUID
    bench_number: str
    bench_type: str
    seat_count: int
    row_number: int
    column_number: int
    is_active: bool
    notes: str | None = None
    seat_positions: list[SeatPositionResponse]
    active_seat_count: int = 0
    disabled_seat_count: int = 0
    created_at: datetime
    updated_at: datetime


class RoomCapacityResponse(BaseModel):
    """Backend-computed physical seating capacity breakdown for a Room."""

    room_id: uuid.UUID
    total_benches: int
    active_benches: int
    inactive_benches: int
    three_seater_benches: int
    active_three_seater_benches: int
    two_seater_benches: int
    active_two_seater_benches: int
    other_benches: int
    total_physical_seats: int
    available_seats: int
    disabled_seats: int
    calculated_capacity: int


class RoomBase(BaseModel):
    """Shared Room fields and validation rules."""

    block_id: uuid.UUID
    room_number: str = Field(..., min_length=1, max_length=32)
    room_name: str | None = Field(default=None, max_length=150)
    floor_number: int = Field(..., ge=-5, le=100)
    room_type: str = Field(default="classroom", min_length=1, max_length=50)
    is_active: bool = True
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("room_number")
    @classmethod
    def normalize_room_number(cls, value: str) -> str:
        cleaned = "".join(value.strip().upper().split())
        if not cleaned:
            raise ValueError("Room number cannot be blank.")
        return cleaned

    @field_validator("room_type")
    @classmethod
    def normalize_room_type(cls, value: str) -> str:
        return _clean_required(value).lower()

    @field_validator("room_name", "notes")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class RoomCreate(RoomBase):
    """Payload to create a Room."""


class RoomUpdate(BaseModel):
    """Payload to update an existing Room."""

    block_id: uuid.UUID | None = None
    room_number: str | None = Field(default=None, min_length=1, max_length=32)
    room_name: str | None = Field(default=None, max_length=150)
    floor_number: int | None = Field(default=None, ge=-5, le=100)
    room_type: str | None = Field(default=None, min_length=1, max_length=50)
    is_active: bool | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("room_number")
    @classmethod
    def normalize_room_number(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = "".join(value.strip().upper().split())
        if not cleaned:
            raise ValueError("Room number cannot be blank.")
        return cleaned

    @field_validator("room_type")
    @classmethod
    def normalize_room_type(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required(value).lower()

    @field_validator("room_name", "notes")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional(value)


class RoomResponse(BaseModel):
    """Full Room representation with nested Block summary and backend-computed capacity."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    block_id: uuid.UUID
    block: BlockSummary
    room_number: str
    room_name: str | None = None
    floor_number: int
    room_type: str
    is_active: bool
    notes: str | None = None
    deactivated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    capacity: RoomCapacityResponse


class RoomStatsResponse(BaseModel):
    """Aggregated room & physical capacity statistics across campus."""

    total_rooms: int
    active_rooms: int
    inactive_rooms: int
    total_benches: int
    total_calculated_capacity: int
    floors: list[int]


class RoomLayoutUpdateRequest(BaseModel):
    """Payload to atomically save a room's physical bench and seat layout.

    Any client-supplied capacity field is ignored (extra fields ignored); capacity
    is always derived strictly by backend logic.
    """

    benches: list[BenchLayoutItemInput]


class RoomLayoutResponse(BaseModel):
    """Full visual layout state and calculated capacity for a room."""

    room: RoomResponse
    benches: list[BenchResponse]
    max_row: int
    max_column: int
    capacity: RoomCapacityResponse


class BenchMutationResponse(BaseModel):
    """Response returned when adding or updating a single bench."""

    bench: BenchResponse
    capacity: RoomCapacityResponse


class BenchDeleteResponse(BaseModel):
    """Response returned when deleting a bench from a room."""

    deleted_bench_id: uuid.UUID
    room_id: uuid.UUID
    capacity: RoomCapacityResponse
