"""Run after migrations: python -m app.seed. Uses only synthetic demo data."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import DEFAULT_USER_ID, SessionLocal
from app.models.booking import Booking
from app.models.expense import Expense
from app.models.place import Place
from app.models.trip import SeedState, Trip

STOPS = [
    ("Eiffel Tower", 48.8584, 2.2945, 1),
    ("Arc de Triomphe", 48.8738, 2.2950, 1),
    ("Louvre Museum", 48.8606, 2.3376, 2),
    ("Notre-Dame Cathedral", 48.8530, 2.3499, 2),
    ("Luxembourg Gardens", 48.8462, 2.3372, 2),
]


def seed_demo(db: Session) -> bool:
    if db.get(SeedState, DEFAULT_USER_ID) is not None:
        return False
    db.add(SeedState(user_id=DEFAULT_USER_ID))
    try:
        # Claim initialization atomically; another startup must not create duplicates.
        db.flush()
    except IntegrityError:
        db.rollback()
        if db.get(SeedState, DEFAULT_USER_ID) is not None:
            return False
        raise
    if db.scalar(select(Trip.id).where(Trip.user_id == DEFAULT_USER_ID).limit(1)) is not None:
        db.commit()
        return False

    trip = Trip(
        name="Paris weekend (sample)",
        region="Paris, France",
        home_currency="EUR",
        start_date=date(2027, 5, 14),
        end_date=date(2027, 5, 16),
    )
    db.add(trip)
    db.flush()
    for name, lat, lng, day in STOPS:
        db.add(
            Place(
                trip_id=trip.id,
                name=name,
                lat=lat,
                lng=lng,
                status="ok",
                day=day,
                provenance=[
                    {
                        "source_id": "Synthetic sample itinerary",
                        "name": name,
                        "mention": f"Day {day}: {name}, Paris",
                        "day": day,
                    }
                ],
            )
        )
    db.add_all(
        [
            Booking(
                trip_id=trip.id,
                type="flight",
                provider="Demo Air (fictional)",
                start_date=date(2027, 5, 14),
                origin="London",
                destination="Paris",
                confirmation_code="DEMO-FLIGHT",
                cost=180,
                currency="EUR",
            ),
            Booking(
                trip_id=trip.id,
                type="hotel",
                provider="Sample Paris Hotel (fictional)",
                start_date=date(2027, 5, 14),
                end_date=date(2027, 5, 16),
                destination="Paris",
                confirmation_code="DEMO-HOTEL",
                cost=420,
                currency="EUR",
            ),
            Expense(
                trip_id=trip.id,
                description="Sample museum tickets",
                category="activities",
                amount=50,
                currency="EUR",
                date=date(2027, 5, 15),
            ),
            Expense(
                trip_id=trip.id,
                description="Sample lunch budget",
                category="food",
                amount=40,
                currency="EUR",
                date=date(2027, 5, 15),
            ),
        ]
    )
    db.commit()
    return True


if __name__ == "__main__":
    with SessionLocal() as session:
        print(
            "Created sample trip." if seed_demo(session) else "Demo initialization already handled."
        )
