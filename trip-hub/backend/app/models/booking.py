from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import DEFAULT_USER_ID, Base


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True, default=DEFAULT_USER_ID)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(20))
    provider: Mapped[str | None] = mapped_column(String(200), default=None)
    start_date: Mapped[date | None] = mapped_column(Date, default=None)
    end_date: Mapped[date | None] = mapped_column(Date, default=None)
    origin: Mapped[str | None] = mapped_column(String(300), default=None)
    destination: Mapped[str | None] = mapped_column(String(300), default=None)
    confirmation_code: Mapped[str | None] = mapped_column(String(100), default=None)
    cost: Mapped[float | None] = mapped_column(Float, default=None)
    currency: Mapped[str | None] = mapped_column(String(3), default=None)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
