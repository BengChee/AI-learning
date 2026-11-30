import io
import json
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfWriter

from app.deps import get_llm, get_vision_factory
from app.main import app
from app.pipeline import bookings as booking_pipeline
from app.pipeline.bookings import UnreadableDocument, extract_booking, normalize_booking_image
from app.providers.fakes import FakeBackend
from app.providers.llm import StructuredLLM

SAMPLES: list[dict[str, Any]] = [
    {
        "text": "Your flight: Air France AF1381 CDG -> LIS, 12 May 2026. Ref: XK92LP. Total EUR 187.40",
        "reply": {
            "type": "flight",
            "provider": "Air France",
            "start_date": "2026-05-12",
            "end_date": "2026-05-12",
            "origin": "CDG",
            "destination": "LIS",
            "confirmation_code": "XK92LP",
            "cost": 187.4,
            "currency": "EUR",
            "confidence": 0.95,
        },
    },
    {
        "text": "Hotel Lumiere, Lisbon. Check-in 12/05/2026, check-out 15/05/2026. Booking 7731-224. $540",
        "reply": {
            "type": "hotel",
            "provider": "Hotel Lumiere",
            "start_date": "2026-05-12",
            "end_date": "2026-05-15",
            "destination": "Lisbon",
            "confirmation_code": "7731-224",
            "cost": 540,
            "currency": "usd",
            "confidence": 0.9,
        },
    },
    {
        "text": "Train Lisboa-Porto, 16 May 2026 09:00. Reservation 99A. Price not shown.",
        "reply": {
            "type": "other",
            "provider": "CP",
            "start_date": "2026-05-16",
            "origin": "Lisboa",
            "destination": "Porto",
            "confirmation_code": "99A",
            "confidence": 0.8,
        },
    },
    {
        "text": "Thanks for your order of 2 books!",
        "reply": {"type": "other", "confidence": 0.1},
    },
]


@pytest.mark.parametrize(
    "sample", SAMPLES, ids=lambda s: s["reply"]["type"] + str(s["reply"]["confidence"])
)
async def test_extracts_booking_fields(sample: dict[str, Any]) -> None:
    backend = FakeBackend([json.dumps(sample["reply"])])
    result = await extract_booking(sample["text"], StructuredLLM(backend))
    assert result.value.type == sample["reply"]["type"]
    assert result.value.confirmation_code == sample["reply"].get("confirmation_code")
    assert result.value.cost == sample["reply"].get("cost")
    assert sample["text"] in backend.requests[0][1]["content"]


async def test_invalid_date_triggers_retry() -> None:
    bad = {"type": "flight", "start_date": "next Tuesday", "confidence": 0.9}
    good = {"type": "flight", "start_date": "2026-05-12", "confidence": 0.9}
    backend = FakeBackend([json.dumps(bad), json.dumps(good)])
    result = await extract_booking("flight", StructuredLLM(backend))
    assert result.value.start_date == date(2026, 5, 12)
    assert len(backend.requests) == 2


def use_llm(reply: dict[str, Any] | None) -> FakeBackend:
    backend = FakeBackend([json.dumps(reply)] if reply else [])
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(backend)
    return backend


def new_trip(client: TestClient) -> int:
    return int(client.post("/trips", json={"name": "T", "home_currency": "USD"}).json()["id"])


def test_paste_edit_list_delete_flow(client: TestClient) -> None:
    trip_id = new_trip(client)
    use_llm(SAMPLES[1]["reply"])
    created = client.post(f"/trips/{trip_id}/bookings", json={"text": SAMPLES[1]["text"]})
    assert created.status_code == 201
    body = created.json()
    assert body["currency"] == "USD"  # normalised to upper case
    assert body["start_date"] == "2026-05-12"

    patched = client.patch(
        f"/trips/{trip_id}/bookings/{body['id']}", json={"cost": 560, "currency": "eur"}
    )
    assert patched.json()["cost"] == 560
    assert patched.json()["currency"] == "EUR"
    assert patched.json()["provider"] == "Hotel Lumiere"  # untouched
    assert patched.json()["confidence"] == 1.0

    assert len(client.get(f"/trips/{trip_id}/bookings").json()) == 1
    assert client.delete(f"/trips/{trip_id}/bookings/{body['id']}").status_code == 204
    assert client.get(f"/trips/{trip_id}/bookings").json() == []


def test_list_is_in_timeline_order(client: TestClient) -> None:
    trip_id = new_trip(client)
    for sample in (SAMPLES[2], SAMPLES[3], SAMPLES[0]):
        use_llm(sample["reply"])
        client.post(f"/trips/{trip_id}/bookings", json={"text": sample["text"]})
    dates = [b["start_date"] for b in client.get(f"/trips/{trip_id}/bookings").json()]
    assert dates == ["2026-05-12", "2026-05-16", None]


def test_text_file_upload(client: TestClient) -> None:
    trip_id = new_trip(client)
    use_llm(SAMPLES[0]["reply"])
    response = client.post(
        f"/trips/{trip_id}/bookings/upload",
        files={"file": ("conf.txt", SAMPLES[0]["text"].encode(), "text/plain")},
    )
    assert response.status_code == 201
    assert response.json()["confirmation_code"] == "XK92LP"


def test_image_upload_is_rejected_clearly(client: TestClient) -> None:
    trip_id = new_trip(client)
    backend = use_llm(None)
    response = client.post(
        f"/trips/{trip_id}/bookings/upload", files={"file": ("a.png", b"\x89PNG", "image/png")}
    )
    assert response.status_code == 422
    assert backend.requests == []


def image_bytes(format: str = "PNG") -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(output, format=format)
    return output.getvalue()


@pytest.mark.parametrize(
    ("format", "mime"), [("PNG", "image/png"), ("JPEG", "image/jpeg"), ("WEBP", "image/webp")]
)
def test_image_upload_uses_vision_not_text_and_saves_booking(
    client: TestClient,
    format: str,
    mime: str,
) -> None:
    trip_id = new_trip(client)
    text_backend = use_llm(None)
    seen: list[tuple[bytes, str]] = []

    def factory(data: bytes, kind: str) -> StructuredLLM:
        seen.append((data, kind))
        return StructuredLLM(FakeBackend([json.dumps(SAMPLES[0]["reply"])]))

    app.dependency_overrides[get_vision_factory] = lambda: factory
    response = client.post(
        f"/trips/{trip_id}/bookings/upload",
        files={"file": ("confirmation", image_bytes(format), mime)},
    )
    assert response.status_code == 201
    assert response.json()["confirmation_code"] == "XK92LP"
    assert len(seen) == 1 and seen[0][1] == "image/png"
    assert text_backend.requests == []


def test_valid_image_without_vision_configuration_has_actionable_error(client: TestClient) -> None:
    trip_id = new_trip(client)
    response = client.post(
        f"/trips/{trip_id}/bookings/upload",
        files={"file": ("a.png", image_bytes(), "image/png")},
    )
    assert response.status_code == 503
    assert "LLM_VISION_MODEL" in response.json()["detail"]


def test_image_limits_and_type_mismatch_do_not_call_provider(client: TestClient) -> None:
    trip_id = new_trip(client)
    backend = use_llm(None)
    for data, kind, expected in [
        (b"x" * 5_000_001, "image/png", 413),
        (image_bytes(), "image/jpeg", 422),
        (b"<svg></svg>", "image/svg+xml", 415),
    ]:
        response = client.post(
            f"/trips/{trip_id}/bookings/upload", files={"file": ("a", data, kind)}
        )
        assert response.status_code == expected
    assert backend.requests == []


def test_pdf_without_text_is_rejected(client: TestClient) -> None:
    trip_id = new_trip(client)
    use_llm(None)
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    buffer = io.BytesIO()
    writer.write(buffer)
    response = client.post(
        f"/trips/{trip_id}/bookings/upload",
        files={"file": ("scan.pdf", buffer.getvalue(), "application/pdf")},
    )
    assert response.status_code == 422
    assert "extractable text" in response.json()["detail"]


def test_llm_failure_is_502_and_unknown_trip_404(client: TestClient) -> None:
    trip_id = new_trip(client)
    app.dependency_overrides[get_llm] = lambda: StructuredLLM(
        FakeBackend(["nope"] * 3), max_retries=2
    )
    assert client.post(f"/trips/{trip_id}/bookings", json={"text": "x"}).status_code == 502
    assert client.post("/trips/999/bookings", json={"text": "x"}).status_code == 404


def test_image_normalization_strips_metadata_and_checks_pixel_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    image = Image.new("RGB", (20, 20))
    metadata = Image.Exif()
    metadata[270] = "Private metadata must not reach the model"
    output = io.BytesIO()
    image.save(output, format="JPEG", exif=metadata)
    normalized = normalize_booking_image(output.getvalue(), "image/jpeg")
    with Image.open(io.BytesIO(normalized)) as clean:
        assert not clean.getexif()
    monkeypatch.setattr(booking_pipeline, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(UnreadableDocument, match="20 megapixels"):
        normalize_booking_image(output.getvalue(), "image/jpeg")
