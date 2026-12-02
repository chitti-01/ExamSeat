"""Tests for physical bench layouts, mixed configurations, seat toggles, capacity, and Alembic schema."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


def _create_block_and_room(api_client: TestClient) -> str:
    block_resp = api_client.post("/api/v1/blocks", json={"code": "ENG", "name": "Engineering Block"})
    assert block_resp.status_code == 201
    room_resp = api_client.post(
        "/api/v1/rooms",
        json={"block_id": block_resp.json()["id"], "room_number": "E-301", "floor_number": 3},
    )
    assert room_resp.status_code == 201
    return str(room_resp.json()["id"])


def test_mixed_bench_layout_capacity_and_disabled_seats(api_client: TestClient) -> None:
    room_id = _create_block_and_room(api_client)

    # Example from specification: 20 three-seater benches (60) + 10 two-seater benches (20) = 80 seats
    benches_payload = []
    idx = 1
    for row in range(1, 7):
        for col in range(1, 6):
            if idx <= 20:
                benches_payload.append(
                    {
                        "bench_number": f"B{idx:02d}",
                        "bench_type": "three_seater",
                        "row_number": row,
                        "column_number": col,
                        "is_active": True,
                    }
                )
            else:
                benches_payload.append(
                    {
                        "bench_number": f"B{idx:02d}",
                        "bench_type": "two_seater",
                        "row_number": row,
                        "column_number": col,
                        "is_active": True,
                    }
                )
            idx += 1

    # Also pass a forged client capacity to verify backend ignores it and computes 80
    save_resp = api_client.put(
        f"/api/v1/rooms/{room_id}/layout",
        json={"benches": benches_payload, "calculated_capacity": 999},
    )
    assert save_resp.status_code == 200
    layout = save_resp.json()
    cap = layout["capacity"]
    assert cap["total_benches"] == 30
    assert cap["three_seater_benches"] == 20
    assert cap["two_seater_benches"] == 10
    assert cap["total_physical_seats"] == 80
    assert cap["available_seats"] == 80
    assert cap["disabled_seats"] == 0
    assert cap["calculated_capacity"] == 80

    # Disable 2 individual seats on bench B01 via PUT /benches/{bench_id}
    first_bench = layout["benches"][0]
    assert len(first_bench["seat_positions"]) == 3
    updated_seats = [
        {
            "position_index": seat["position_index"],
            "position_label": seat["position_label"],
            "seat_number": seat["seat_number"],
            "is_active": seat["position_index"] != 2,  # disable middle seat
        }
        for seat in first_bench["seat_positions"]
    ]
    bench_upd = api_client.put(
        f"/api/v1/benches/{first_bench['id']}",
        json={"seat_positions": updated_seats},
    )
    assert bench_upd.status_code == 200
    assert bench_upd.json()["capacity"]["available_seats"] == 79
    assert bench_upd.json()["capacity"]["disabled_seats"] == 1
    assert bench_upd.json()["capacity"]["calculated_capacity"] == 79

    # Convert bench B01 from three_seater -> two_seater (80 - 1 = 79 physical seats, all active = 79)
    type_change = api_client.put(
        f"/api/v1/benches/{first_bench['id']}",
        json={"bench_type": "two_seater"},
    )
    assert type_change.status_code == 200
    assert type_change.json()["bench"]["seat_count"] == 2
    assert len(type_change.json()["bench"]["seat_positions"]) == 2
    assert type_change.json()["capacity"]["three_seater_benches"] == 19
    assert type_change.json()["capacity"]["two_seater_benches"] == 11
    assert type_change.json()["capacity"]["calculated_capacity"] == 79

    # Deactivate a two-seater bench -> reduces active capacity by 2
    second_bench = layout["benches"][20]
    deact_bench = api_client.put(
        f"/api/v1/benches/{second_bench['id']}",
        json={"is_active": False},
    )
    assert deact_bench.status_code == 200
    assert deact_bench.json()["capacity"]["calculated_capacity"] == 77
    assert deact_bench.json()["capacity"]["disabled_seats"] == 2

    # Check GET /capacity and GET /layout
    cap_resp = api_client.get(f"/api/v1/rooms/{room_id}/capacity")
    assert cap_resp.status_code == 200
    assert cap_resp.json()["calculated_capacity"] == 77

    get_layout = api_client.get(f"/api/v1/rooms/{room_id}/layout")
    assert get_layout.status_code == 200
    assert get_layout.json()["max_row"] == 6
    assert get_layout.json()["max_column"] == 5

    # Delete a bench via DELETE /benches/{bench_id}
    del_bench = api_client.delete(f"/api/v1/benches/{second_bench['id']}")
    assert del_bench.status_code == 200
    assert del_bench.json()["capacity"]["total_benches"] == 29
    assert del_bench.json()["capacity"]["calculated_capacity"] == 77


def test_individual_bench_addition_and_invalid_layout_handling(api_client: TestClient) -> None:
    room_id = _create_block_and_room(api_client)

    # Add two-seater bench via POST /rooms/{room_id}/benches
    add_2s = api_client.post(
        f"/api/v1/rooms/{room_id}/benches",
        json={
            "bench_number": "R1-B1",
            "bench_type": "two_seater",
            "row_number": 1,
            "column_number": 1,
        },
    )
    assert add_2s.status_code == 201
    assert add_2s.json()["capacity"]["calculated_capacity"] == 2

    # Duplicate coordinates -> 409
    dup_coord = api_client.post(
        f"/api/v1/rooms/{room_id}/benches",
        json={
            "bench_number": "R1-B2",
            "bench_type": "three_seater",
            "row_number": 1,
            "column_number": 1,
        },
    )
    assert dup_coord.status_code == 409

    # Invalid layout: overlapping coordinates
    bad_overlap = api_client.put(
        f"/api/v1/rooms/{room_id}/layout",
        json={
            "benches": [
                {"bench_number": "B1", "bench_type": "three_seater", "row_number": 1, "column_number": 1},
                {"bench_number": "B2", "bench_type": "two_seater", "row_number": 1, "column_number": 1},
            ]
        },
    )
    assert bad_overlap.status_code == 400

    # Invalid layout: wrong seat_positions count for three_seater
    bad_seats = api_client.put(
        f"/api/v1/rooms/{room_id}/layout",
        json={
            "benches": [
                {
                    "bench_number": "B1",
                    "bench_type": "three_seater",
                    "row_number": 1,
                    "column_number": 1,
                    "seat_positions": [{"position_index": 1, "is_active": True}],
                }
            ]
        },
    )
    assert bad_seats.status_code == 400


def test_alembic_upgrade_on_clean_sqlite_file(tmp_path: Path, monkeypatch: object) -> None:
    db_file = tmp_path / "alembic_test.sqlite3"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("DATABASE_URL", db_url)  # type: ignore[attr-defined]

    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        alembic_cfg = Config(str(backend_dir / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(alembic_cfg, "head")
    finally:
        get_settings.cache_clear()

    assert db_file.exists()
