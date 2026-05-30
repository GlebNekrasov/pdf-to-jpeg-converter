"""PDF → JPEG via PDFium (same engine family as CloudConvert pdfium)."""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image


@dataclass(frozen=True)
class ConvertOptions:
    pixel_density: int = 300
    quality: int = 90

    @property
    def scale(self) -> float:
        # PDF user space: 1 point = 1/72 inch
        return self.pixel_density / 72.0


@dataclass(frozen=True)
class JpegPage:
    page_index: int  # 0-based
    data: bytes
    filename: str


def _page_to_jpeg(page: pdfium.PdfPage, options: ConvertOptions) -> bytes:
    bitmap = page.render(scale=options.scale)
    try:
        pil_image: Image.Image = bitmap.to_pil()
        buffer = io.BytesIO()
        pil_image.convert("RGB").save(
            buffer,
            format="JPEG",
            quality=options.quality,
            optimize=True,
        )
        return buffer.getvalue()
    finally:
        bitmap.close()


def convert_pdf(
    pdf_bytes: bytes,
    *,
    options: ConvertOptions | None = None,
    stem: str = "page",
) -> list[JpegPage]:
    opts = options or ConvertOptions()
    pdf = pdfium.PdfDocument(pdf_bytes)
    try:
        pages: list[JpegPage] = []
        for index in range(len(pdf)):
            page = pdf[index]
            jpeg_bytes = _page_to_jpeg(page, opts)
            suffix = f"{index + 1:03d}" if len(pdf) > 1 else ""
            name = f"{stem}{suffix}.jpg" if suffix else f"{stem}.jpg"
            pages.append(JpegPage(page_index=index, data=jpeg_bytes, filename=name))
        return pages
    finally:
        pdf.close()


def convert_pdf_file(
    input_path: str | Path,
    output_dir: str | Path,
    *,
    options: ConvertOptions | None = None,
) -> list[Path]:
    path = Path(input_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    pdf_bytes = path.read_bytes()
    stem = path.stem
    written: list[Path] = []

    for page in convert_pdf(pdf_bytes, options=options, stem=stem):
        target = out / page.filename
        target.write_bytes(page.data)
        written.append(target)

    return written
