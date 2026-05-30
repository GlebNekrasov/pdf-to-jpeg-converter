#!/usr/bin/env python3
"""Local CLI to test PDF → JPEG conversion (no Docker / no HTTP)."""

from __future__ import annotations

import argparse
from pathlib import Path

from converter import ConvertOptions, convert_pdf_file


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert PDF pages to JPEG using PDFium (pypdfium2).",
    )
    parser.add_argument("pdf", type=Path, help="Input PDF file")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Directory for JPEG files (default: ./output)",
    )
    parser.add_argument(
        "--pixel-density",
        type=int,
        default=300,
        help="Target DPI (CloudConvert pixel_density, default: 300)",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=90,
        help="JPEG quality 1–100 (default: 90)",
    )
    args = parser.parse_args()

    if not args.pdf.is_file():
        raise SystemExit(f"File not found: {args.pdf}")

    options = ConvertOptions(
        pixel_density=args.pixel_density,
        quality=args.quality,
    )
    written = convert_pdf_file(args.pdf, args.output_dir, options=options)

    print(f"Converted {len(written)} page(s) -> {args.output_dir.resolve()}")
    for path in written:
        print(f"  {path.name} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
