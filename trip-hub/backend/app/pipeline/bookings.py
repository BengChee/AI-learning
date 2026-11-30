import io

from PIL import Image, ImageOps, UnidentifiedImageError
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


IMAGE_TYPES = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
MAX_IMAGE_PIXELS = 20_000_000


def normalize_booking_image(data: bytes, media_type: str) -> bytes:
    try:
        with Image.open(io.BytesIO(data), formats=list(IMAGE_TYPES)) as image:
            if IMAGE_TYPES.get(image.format or "") != media_type:
                raise UnreadableDocument("Image contents do not match the declared type.")
            if image.width * image.height > MAX_IMAGE_PIXELS or getattr(image, "n_frames", 1) != 1:
                raise UnreadableDocument("Use a single image of at most 20 megapixels.")
            image.verify()
        with Image.open(io.BytesIO(data), formats=list(IMAGE_TYPES)) as image:
            oriented = ImageOps.exif_transpose(image).convert("RGB")
            # Rebuild pixels only: do not forward EXIF/GPS or other embedded metadata.
            clean = Image.new("RGB", oriented.size)
            clean.paste(oriented)
            output = io.BytesIO()
            clean.save(output, format="PNG")
        if output.tell() > 5_000_000:
            raise UnreadableDocument("Decoded image is too large; upload a smaller crop.")
        return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as err:
        raise UnreadableDocument(
            "Could not read the image; upload a valid PNG, JPEG or WebP."
        ) from err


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
