"""Тесты pdf_engine (без Qt)."""

from pathlib import Path

import fitz
import pytest

from redos_pdf_gui import pdf_engine


@pytest.fixture
def three_page_pdf(tmp_path: Path) -> Path:
    doc = fitz.open()
    for _ in range(3):
        page = doc.new_page(width=200, height=200)
        page.insert_text((72, 72), "x")
    p = tmp_path / "t.pdf"
    doc.save(p)
    doc.close()
    return p


def test_open_and_rotate(three_page_pdf: Path) -> None:
    doc = pdf_engine.open_document(three_page_pdf)
    pdf_engine.rotate_pages(doc, [0], 90)
    assert doc.load_page(0).rotation == 90
    doc.close()


def test_delete_pages(three_page_pdf: Path) -> None:
    doc = pdf_engine.open_document(three_page_pdf)
    pdf_engine.delete_pages(doc, [1])
    assert len(doc) == 2
    doc.close()


def test_extract_and_reorder(three_page_pdf: Path) -> None:
    doc = pdf_engine.open_document(three_page_pdf)
    part = pdf_engine.extract_pages(doc, [2])
    assert len(part) == 1
    part.close()
    new_doc = pdf_engine.reorder_pages(doc, [2, 0, 1])
    assert len(new_doc) == 3
    new_doc.close()
    doc.close()


def test_split_each(three_page_pdf: Path, tmp_path: Path) -> None:
    doc = pdf_engine.open_document(three_page_pdf)
    out = pdf_engine.split_each_page(doc, tmp_path, "t.pdf")
    assert len(out) == 3
    doc.close()


def test_merge_pdfs(three_page_pdf: Path, tmp_path: Path) -> None:
    out = tmp_path / "merged.pdf"
    pdf_engine.merge_pdfs([three_page_pdf, three_page_pdf], out)
    doc = pdf_engine.open_document(out)
    assert len(doc) == 6
    doc.close()


def test_reorder_invalid(three_page_pdf: Path) -> None:
    doc = pdf_engine.open_document(three_page_pdf)
    with pytest.raises(pdf_engine.PdfEngineError):
        pdf_engine.reorder_pages(doc, [0, 1])
    doc.close()
