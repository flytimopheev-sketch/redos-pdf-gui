"""Рендер страниц и запись улучшенных страниц в PDF."""

from __future__ import annotations

from collections.abc import Callable
from typing import Sequence

import fitz
from PIL import Image

from redos_pdf_gui.image_adjust import AdjustParams, adjust_pil_image, pil_from_pixmap, pil_to_jpeg_bytes

DEFAULT_PREVIEW_DPI = 110
DEFAULT_OUTPUT_DPI = 150


def render_page_pil(doc: fitz.Document, page_index: int, *, dpi: int) -> Image.Image:
    page = doc.load_page(page_index)
    matrix = fitz.Matrix(dpi / 72.0, dpi / 72.0)
    pix = page.get_pixmap(matrix=matrix, alpha=False)
    return pil_from_pixmap(pix)


def render_adjusted_preview(
    doc: fitz.Document,
    page_index: int,
    params: AdjustParams,
    *,
    dpi: int = DEFAULT_PREVIEW_DPI,
) -> Image.Image:
    base = render_page_pil(doc, page_index, dpi=dpi)
    return adjust_pil_image(base, params)


def insert_pil_as_page(out_doc: fitz.Document, rect: fitz.Rect, image: Image.Image) -> None:
    page = out_doc.new_page(width=rect.width, height=rect.height)
    stream = pil_to_jpeg_bytes(image)
    page.insert_image(page.rect, stream=stream)


def replace_page_with_pil(
    doc: fitz.Document,
    page_index: int,
    image: Image.Image,
) -> None:
    page = doc.load_page(page_index)
    rect = page.rect
    stream = pil_to_jpeg_bytes(image)
    page.clean_contents()
    page.insert_image(rect, stream=stream)


def build_document_with_enhancements(
    source: fitz.Document,
    indices: Sequence[int],
    params: AdjustParams,
    *,
    output_dpi: int = DEFAULT_OUTPUT_DPI,
    progress: Callable[[int, int], None] | None = None,
) -> fitz.Document:
    """Новый PDF: указанные страницы — с коррекцией, остальные — как в источнике."""
    enhance = set(indices)
    total = len(source)
    out = fitz.open()
    try:
        for i in range(total):
            if progress:
                progress(i + 1, total)
            if i in enhance:
                pil = render_page_pil(source, i, dpi=output_dpi)
                pil = adjust_pil_image(pil, params)
                rect = source.load_page(i).rect
                insert_pil_as_page(out, rect, pil)
            else:
                out.insert_pdf(source, from_page=i, to_page=i)
        return out
    except Exception:
        out.close()
        raise


def apply_enhancements_inplace(
    doc: fitz.Document,
    indices: Sequence[int],
    params: AdjustParams,
    *,
    output_dpi: int = DEFAULT_OUTPUT_DPI,
    progress: Callable[[int, int], None] | None = None,
) -> None:
    """Заменить страницы в открытом документе (растровая вставка)."""
    for n, i in enumerate(sorted(set(indices))):
        if progress:
            progress(n + 1, len(indices))
        pil = render_page_pil(doc, i, dpi=output_dpi)
        pil = adjust_pil_image(pil, params)
        replace_page_with_pil(doc, i, pil)
