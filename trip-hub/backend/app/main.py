from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import bookings, expenses, imports, transport, trips
from app.config import settings

app = FastAPI(title="Trip Hub API")
app.include_router(trips.router)
app.include_router(imports.router)
app.include_router(transport.router)
app.include_router(bookings.router)
app.include_router(expenses.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
