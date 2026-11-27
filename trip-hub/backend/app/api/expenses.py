from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import DEFAULT_USER_ID, get_db
from app.lib.summary import BOOKING_CATEGORY, summarize
from app.models.booking import Booking
from app.models.expense import Expense
from app.models.trip import Trip
from app.schemas.expense import ExpenseIn, ExpenseRead, Summary, SummaryItem

router = APIRouter(prefix="/trips/{trip_id}/expenses", tags=["expenses"])

DbSession = Annotated[Session, Depends(get_db)]


def _get_trip(db: Session, trip_id: int) -> Trip:
    trip = db.get(Trip, trip_id)
    if trip is None or trip.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    return trip


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
def create_expense(trip_id: int, payload: ExpenseIn, db: DbSession) -> Expense:
    _get_trip(db, trip_id)
    data = payload.model_dump()
    data["currency"] = data["currency"].upper()
    expense = Expense(user_id=DEFAULT_USER_ID, trip_id=trip_id, **data)
    db.add(expense)
    db.commit()
    return expense


@router.get("", response_model=list[ExpenseRead])
def list_expenses(trip_id: int, db: DbSession) -> list[Expense]:
    _get_trip(db, trip_id)
    query = select(Expense).where(Expense.trip_id == trip_id, Expense.user_id == DEFAULT_USER_ID)
    return list(db.scalars(query.order_by(Expense.date.is_(None), Expense.date, Expense.id)))


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(trip_id: int, expense_id: int, db: DbSession) -> Response:
    expense = db.get(Expense, expense_id)
    if expense is None or expense.trip_id != trip_id or expense.user_id != DEFAULT_USER_ID:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    db.delete(expense)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/summary", response_model=Summary)
def expense_summary(trip_id: int, db: DbSession) -> Summary:
    trip = _get_trip(db, trip_id)
    items = [
        SummaryItem(
            description=e.description,
            category=e.category,  # type: ignore[arg-type]
            amount=e.amount,
            currency=e.currency,
            date=e.date,
            source="expense",
            source_id=e.id,
            home_amount=None,
        )
        for e in db.scalars(
            select(Expense).where(Expense.trip_id == trip_id, Expense.user_id == DEFAULT_USER_ID)
        )
    ]
    # A booking with a cost counts as an expense on its start date.
    bookings = db.scalars(
        select(Booking).where(
            Booking.trip_id == trip_id,
            Booking.user_id == DEFAULT_USER_ID,
            Booking.cost.is_not(None),
            Booking.currency.is_not(None),
        )
    )
    for b in bookings:
        assert b.cost is not None and b.currency is not None
        items.append(
            SummaryItem(
                description=" ".join(filter(None, [b.type.capitalize(), b.provider])),
                category=BOOKING_CATEGORY.get(b.type, "other"),  # type: ignore[arg-type]
                amount=b.cost,
                currency=b.currency,
                date=b.start_date,
                source="booking",
                source_id=b.id,
                home_amount=None,
            )
        )
    items.sort(key=lambda i: (i.date is None, i.date, i.source, i.source_id))
    return summarize(items, trip.home_currency)
