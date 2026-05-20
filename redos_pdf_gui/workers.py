"""Фоновые задачи: превью и пакетное улучшение страниц."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import fitz
from PIL import Image
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from redos_pdf_gui.image_adjust import AdjustParams
from redos_pdf_gui.pdf_enhance import (
    DEFAULT_OUTPUT_DPI,
    DEFAULT_PREVIEW_DPI,
    apply_enhancements_inplace,
    build_document_with_enhancements,
    render_adjusted_preview,
)


def pil_to_qimage(img: Image.Image) -> QImage:
    rgb = img.convert("RGB")
    w, h = rgb.size
    data = rgb.tobytes("raw", "RGB")
    qimg = QImage(data, w, h, w * 3, QImage.Format_RGB888)
    return qimg.copy()


class PreviewRenderWorker(QObject):
    finished = Signal(QImage)
    failed = Signal(str)

    def __init__(
        self,
        doc: fitz.Document,
        page_index: int,
        params: AdjustParams,
        *,
        dpi: int = DEFAULT_PREVIEW_DPI,
    ) -> None:
        super().__init__()
        self._doc = doc
        self._page_index = page_index
        self._params = params
        self._dpi = dpi

    def run(self) -> None:
        try:
            pil = render_adjusted_preview(
                self._doc,
                self._page_index,
                self._params,
                dpi=self._dpi,
            )
            self.finished.emit(pil_to_qimage(pil))
        except Exception as e:  # noqa: BLE001 — показать пользователю
            self.failed.emit(str(e))


class ApplyEnhanceWorker(QObject):
    progress = Signal(int, int)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        source_path: Path,
        out_path: Path | None,
        indices: Sequence[int],
        params: AdjustParams,
        *,
        inplace: bool,
        output_dpi: int = DEFAULT_OUTPUT_DPI,
    ) -> None:
        super().__init__()
        self._source_path = source_path
        self._out_path = out_path
        self._indices = list(indices)
        self._params = params
        self._inplace = inplace
        self._output_dpi = output_dpi

    def run(self) -> None:
        doc = fitz.open(self._source_path)
        try:

            def on_progress(cur: int, total: int) -> None:
                self.progress.emit(cur, total)

            if self._inplace:
                apply_enhancements_inplace(
                    doc,
                    self._indices,
                    self._params,
                    output_dpi=self._output_dpi,
                    progress=on_progress,
                )
                path = self._out_path or self._source_path
                doc.save(path, garbage=4, deflate=True)
                self.finished.emit(str(path))
            else:
                if not self._out_path:
                    self.failed.emit("Не указан файл для сохранения.")
                    return
                new_doc = build_document_with_enhancements(
                    doc,
                    self._indices,
                    self._params,
                    output_dpi=self._output_dpi,
                    progress=on_progress,
                )
                try:
                    new_doc.save(self._out_path, garbage=4, deflate=True)
                finally:
                    new_doc.close()
                self.finished.emit(str(self._out_path))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))
        finally:
            doc.close()
