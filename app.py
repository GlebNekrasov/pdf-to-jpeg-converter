"""HTTP API for PDF → JPEG (PDFium)."""

from __future__ import annotations

import io
import logging
import zipfile

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from auth import require_api_key
from converter import ConvertOptions, JpegPage, convert_pdf
from settings import get_settings

logger = logging.getLogger(__name__)

app = FastAPI(
    title="PDF to JPEG",
    version="1.0.0",
    description="Convert PDF to JPEG via PDFium (CloudConvert-compatible defaults).",
)


@app.on_event("startup")
def on_startup() -> None:
    settings = get_settings()
    if settings.api_key:
        logger.info("API key auth enabled")
    else:
        logger.warning("API_KEY not set — /convert is open (set API_KEY for production)")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def root() -> dict[str, object]:
    settings = get_settings()
    return {
        "service": "pdf-to-jpeg",
        "engine": "pdfium",
        "endpoints": {
            "health": "GET /health",
            "convert": "POST /convert (multipart field: file)",
        },
        "defaults": {"pixel_density": 300, "quality": 90},
        "auth": "X-API-Key header" if settings.api_key else None,
    }


def _zip_response(
    pages: list[JpegPage],
    stem: str,
    common_headers: dict[str, str],
) -> Response:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for page in pages:
            archive.writestr(page.filename, page.data)

    zip_name = f"{stem}.zip"
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers={
            **common_headers,
            "Content-Disposition": f'attachment; filename="{zip_name}"',
            "X-Filename": zip_name,
        },
    )


@app.post("/convert", dependencies=[Depends(require_api_key)])
async def convert_endpoint(
    file: UploadFile = File(..., description="PDF file"),
    pixel_density: int = Query(300, ge=72, le=600),
    quality: int = Query(90, ge=1, le=100),
    as_zip: bool = Query(
        False,
        description="Return ZIP even for a single-page PDF",
    ),
) -> Response:
    settings = get_settings()

    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Expected a .pdf file")

    raw = await file.read()
    if not raw:
        raise HTTPException(400, "Empty file")
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            413,
            f"File too large (max {settings.max_upload_mb} MB)",
        )

    stem = filename.rsplit(".", 1)[0] or "page"
    options = ConvertOptions(pixel_density=pixel_density, quality=quality)

    try:
        pages = convert_pdf(raw, options=options, stem=stem)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Conversion failed")
        raise HTTPException(422, f"Conversion failed: {exc}") from exc

    if not pages:
        raise HTTPException(422, "PDF has no pages")

    common_headers = {
        "X-Page-Count": str(len(pages)),
        "X-Pixel-Density": str(pixel_density),
        "X-Jpeg-Quality": str(quality),
    }

    if len(pages) == 1 and not as_zip:
        page = pages[0]
        return Response(
            content=page.data,
            media_type="image/jpeg",
            headers={
                **common_headers,
                "Content-Disposition": f'inline; filename="{page.filename}"',
                "X-Filename": page.filename,
            },
        )

    return _zip_response(pages, stem, common_headers)
