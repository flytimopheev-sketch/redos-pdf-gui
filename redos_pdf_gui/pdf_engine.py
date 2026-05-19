"""Операции с PDF на базе PyMuPDF (без Qt)."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import fitz  # PyMuPDF


class PdfEngineError(RuntimeError):
    pass


def open_document(path: str | Path) -> fitz.Document:
    p = Path(path)
    if not p.is_file():
        raise PdfEngineError(f"Файл не найден: {p}")
    try:
        return fitz.open(p)
    except RuntimeError as e:
        raise PdfEngineError(f"Не удалось открыть PDF: {e}") from e


def save_document(doc: fitz.Document, path: str | Path) -> None:
    try:
        doc.save(Path(path), garbage=4, deflate=True)
    except RuntimeError as e:
        raise PdfEngineError(f"Ошибка сохранения: {e}") from e


def rotate_pages(doc: fitz.Document, indices: Sequence[int], degrees: int) -> None:
    if degrees not in (90, 180, 270, -90):
        raise PdfEngineError("degrees должен быть 90, 180, 270 или -90")
    for i in indices:
        page = doc.load_page(i)
        cur = page.rotation
        page.set_rotation((cur + degrees) % 360)


def delete_pages(doc: fitz.Document, indices: Sequence[int]) -> None:
    for i in sorted(set(indices), reverse=True):
        if 0 <= i < len(doc):
            doc.delete_page(i)


def extract_pages(doc: fitz.Document, indices: Sequence[int]) -> fitz.Document:
    out = fitz.open()
    for i in sorted(set(indices)):
        if 0 <= i < len(doc):
            out.insert_pdf(doc, from_page=i, to_page=i)
    return out


def reorder_pages(doc: fitz.Document, new_order: Sequence[int]) -> fitz.Document:
    n = len(doc)
    if sorted(new_order) != list(range(n)):
        raise PdfEngineError("new_order должен быть перестановкой всех страниц")
    out = fitz.open()
    for i in new_order:
        out.insert_pdf(doc, from_page=i, to_page=i)
    return out


def split_each_page(doc: fitz.Document, out_dir: Path, basename: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    stem = Path(basename).stem
    for i in range(len(doc)):
        single = fitz.open()
        single.insert_pdf(doc, from_page=i, to_page=i)
        path = out_dir / f"{stem}_p{i + 1:04d}.pdf"
        single.save(path, garbage=4, deflate=True)
        single.close()
        saved.append(path)
    return saved


def split_ranges(doc: fitz.Document, ranges: Sequence[tuple[int, int]], out_dir: Path, basename: str) -> list[Path]:
    """ranges — полуинтервалы [start, end) в нумерации с 0, как в Python."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(basename).stem
    saved: list[Path] = []
    for idx, (a, b) in enumerate(ranges):
        if a < 0 or b > len(doc) or a >= b:
            raise PdfEngineError(f"Неверный диапазон страниц: [{a}, {b})")
        part = fitz.open()
        part.insert_pdf(doc, from_page=a, to_page=b - 1)
        path = out_dir / f"{stem}_part{idx + 1:03d}.pdf"
        part.save(path, garbage=4, deflate=True)
        part.close()
        saved.append(path)
    return saved


def images_to_pdf(image_paths: Sequence[str | Path], out_path: str | Path) -> None:
    doc = fitz.open()
    try:
        for img_path in image_paths:
            p = Path(img_path)
            if not p.is_file():
                raise PdfEngineError(f"Нет файла: {p}")
            img = fitz.open(p)
            try:
                if len(img) != 1:
                    raise PdfEngineError(f"Ожидается растровое изображение: {p}")
                pdfbytes = img.convert_to_pdf()
                img_pdf = fitz.open("pdf", pdfbytes)
                try:
                    doc.insert_pdf(img_pdf)
                finally:
                    img_pdf.close()
            finally:
                img.close()
        doc.save(Path(out_path), garbage=4, deflate=True)
    finally:
        doc.close()


def pdf_to_images(doc: fitz.Document, out_dir: Path, dpi: int = 150, fmt: str = "png") -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    matrix = fitz.Matrix(dpi / 72.0, dpi / 72.0)
    saved: list[Path] = []
    ext = fmt.lower().lstrip(".")
    if ext not in ("png", "jpg", "jpeg", "ppm", "pam"):
        raise PdfEngineError(f"Неподдерживаемый формат: {fmt}")
    for i in range(len(doc)):
        page = doc.load_page(i)
        pix = page.get_pixmap(matrix=matrix, alpha=False)
        name = out_dir / f"page_{i + 1:04d}.{ext if ext != 'jpeg' else 'jpg'}"
        pix.save(name)
        saved.append(name)
    return saved


def organize_pdfs(
    folder: Path,
    dest: Path | None = None,
    *,
    sort_by: str = "name",
) -> list[Path]:
    """Скопировать PDF из folder в dest (или в подпапку sorted), отсортировав."""
    if not folder.is_dir():
        raise PdfEngineError(f"Не каталог: {folder}")
    pdfs = sorted(folder.glob("*.pdf"), key=lambda p: p.name.lower())
    if sort_by == "mtime":
        pdfs = sorted(pdfs, key=lambda p: p.stat().st_mtime)
    elif sort_by != "name":
        raise PdfEngineError("sort_by: 'name' или 'mtime'")
    dest = dest or (folder / "sorted_pdfs")
    dest.mkdir(parents=True, exist_ok=True)
    out: list[Path] = []
    for i, src in enumerate(pdfs):
        target = dest / f"{i + 1:04d}_{src.name}"
        shutil.copy2(src, target)
        out.append(target)
    return out


def run_ocrmypdf(in_path: Path, out_path: Path, *, lang: str = "rus+eng") -> None:
    exe = shutil.which("ocrmypdf")
    if not exe:
        raise PdfEngineError(
            "Не найден ocrmypdf. Установите пакет (например python3-ocrmypdf или pip) "
            "и tesseract-ocr с языковыми данными."
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        exe,
        "-l",
        lang,
        "--skip-text",
        str(in_path),
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise PdfEngineError(
            f"ocrmypdf завершился с кодом {proc.returncode}:\n{proc.stderr or proc.stdout}"
        )


@dataclass
class PageInfo:
    index: int
    label: str
    rotation: int


def list_page_info(doc: fitz.Document) -> list[PageInfo]:
    out: list[PageInfo] = []
    for i in range(len(doc)):
        rot = doc.load_page(i).rotation
        out.append(PageInfo(i, f"Стр. {i + 1} (↻{rot}°)", rot))
    return out
