import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.providers.llm import LLMProvider, LLMResult
from app.schemas.booking import BookingExtraction

BOOKING_SYSTEM = """\
You read one travel booking confirmation (flight, hotel or other) and extract its details.

Rules:
- type: "flight" for airline tickets, "hotel" for accommodation, otherwise "other" \
(train, car rental, tour).
- provider: airline, hotel or company name as written.
- start_date / end_date: YYYY-MM-DD. Flights: departure and arrival date. Hotels: check-in and \
check-out. Use null when a date is not stated or the year cannot be inferred.
- origin: departure airport or city (flights only). destination: arrival airport or city; for \
hotels the hotel's city or address.
- confirmation_code: the booking reference exactly as written; null if absent.
- cost: the total price as a plain number (no symbols or thousands separators); currency: \
3-letter ISO code. Both null if no total price is given. Do not add up line items yourself.
- Never invent values. confidence: 0 to 1, below 0.5 if this does not look like a booking.
"""


class UnreadableDocument(Exception):
    pass


async def extract_booking(text: str, llm: LLMProvider) -> LLMResult[BookingExtraction]:
    return await llm.structured(BOOKING_SYSTEM, text.strip(), BookingExtraction)


def text_from_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except (PyPdfError, ValueError, OSError) as err:
        raise UnreadableDocument(f"Could not read the PDF: {err}") from err
    if not text.strip():
        raise UnreadableDocument("The PDF has no extractable text (scanned documents need OCR)")
    return text
