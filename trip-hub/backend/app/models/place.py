from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import DEFAULT_USER_ID, Base


class Place(Base):
    __tablename__ = "places"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True, default=DEFAULT_USER_ID)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(300))
    lat: Mapped[float | None] = mapped_column(Float, default=None)
    lng: Mapped[float | None] = mapped_column(Float, default=None)
    status: Mapped[str] = mapped_column(String(20))
    day: Mapped[int | None] = mapped_column(Integer, default=None)
    day_conflict: Mapped[bool] = mapped_column(default=False)
    candidates: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    provenance: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)


class ImportRun(Base):
    __tablename__ = "import_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True, default=DEFAULT_USER_ID)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    model: Mapped[str] = mapped_column(String(100), default="")
    sources_count: Mapped[int] = mapped_column(Integer)
    places_count: Mapped[int] = mapped_column(Integer)
    # Null for runs imported before the split was recorded.
    new_places_count: Mapped[int | None] = mapped_column(Integer, default=None)
    matched_places_count: Mapped[int | None] = mapped_column(Integer, default=None)
    llm_calls: Mapped[int] = mapped_column(Integer, default=0)
    tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    cost_usd: Mapped[float | None] = mapped_column(Float, default=None)
    failed_sources: Mapped[list[str]] = mapped_column(JSON, default=list)
    # "captured", "disabled" (capture off), "deleted" or "unavailable" (runs before traces).
    trace_status: Mapped[str] = mapped_column(
        String(20), default="unavailable", server_default="unavailable"
    )


class RunTraceStep(Base):
    """One pipeline step of an import run, kept for debugging. Deleted with its run."""

    __tablename__ = "run_trace_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("import_runs.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer)
    stage: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20))
    error: Mapped[str | None] = mapped_column(Text, default=None)
    prompt: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)
    attempts: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    output: Mapped[dict[str, Any] | None] = mapped_column(JSON, default=None)
    usage: Mapped[dict[str, Any] | None] = mapped_column(JSON, default=None)
