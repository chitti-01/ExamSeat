"""Re-export of the deterministic elective allocator under allocation services."""

from app.services.elective.elective_allocator import allocate_elective_candidates

__all__ = ["allocate_elective_candidates"]
