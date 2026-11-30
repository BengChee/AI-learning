"""Isolated browser fixture server. Never import this module from production startup."""

import asyncio
import json
from collections.abc import AsyncIterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, enable_sqlite_foreign_keys, get_db
from app.deps import get_geocoder, get_llm, get_router, get_vision_factory
from app.main import app
from app.providers.llm import Completion, Messages, StructuredLLM, Usage
from app.providers.nominatim import GeoCandidate
from app.providers.osrm import StraightLineRouter
from app.seed import STOPS, seed_demo

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
enable_sqlite_foreign_keys(engine)
db_lock = asyncio.Lock()
Base.metadata.create_all(engine)
with Session(engine) as db:
    seed_demo(db)


async def fixture_db() -> AsyncIterator[Session]:
    # StaticPool shares one connection; overlapping sessions can roll back each other.
    async with db_lock:
        with Session(engine, expire_on_commit=False) as db:
            yield db


class FixtureBackend:
    model = "browser-fixture (not a live model)"

    async def complete(self, messages: Messages) -> Completion:
        if "booking confirmation" in messages[0]["content"]:
            hotel = "hotel" in messages[1]["content"].lower()
            body: object = {
                "type": "hotel" if hotel else "flight",
                "provider": "Demo Hotel" if hotel else "Demo Air",
                "cost": 420 if hotel else 180,
                "currency": "EUR",
                "start_date": "2027-05-14",
                "confidence": 0.9,
            }
        elif messages[1]["content"].startswith("A: "):
            body = {"same": False, "reason": "distinct synthetic landmarks"}
        else:
            body = {
                "places": [
                    {
                        "name": name,
                        "mention": name,
                        "city": "Paris",
                        "country": "France",
                        "day": day,
                        "confidence": 0.95,
                    }
                    for name, _, _, day in STOPS
                ]
            }
        return Completion(
            text=json.dumps(body),
            usage=Usage(
                model=self.model,
                prompt_tokens=100,
                completion_tokens=80,
                latency_ms=20,
            ),
        )


class FixtureGeocoder:
    async def search(self, query: str, country_code: str | None = None) -> list[GeoCandidate]:
        return [
            GeoCandidate(
                provider_id=f"fixture/{index}",
                display_name=f"{name}, Paris",
                lat=lat,
                lng=lng,
                country_code="fr",
            )
            for index, (name, lat, lng, _) in enumerate(STOPS)
            if query.startswith(name)
        ]


def fixture_llm() -> StructuredLLM:
    return StructuredLLM(FixtureBackend())


app.dependency_overrides[get_db] = fixture_db
app.dependency_overrides[get_llm] = fixture_llm
app.dependency_overrides[get_geocoder] = FixtureGeocoder
app.dependency_overrides[get_router] = StraightLineRouter
app.dependency_overrides[get_vision_factory] = lambda: lambda data, kind: fixture_llm()
