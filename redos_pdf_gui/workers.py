"""Фоновые задачи (OCR, тяжёлое сохранение)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from redos_pdf_gui import pdf_engine


class OcrWorker(QObject):
    finished = Signal(str)  # path or ""
    failed = Signal(str)

    def __init__(self, in_path: Path, out_path: Path, lang: str = "rus+eng") -> None:
        super().__init__()
        self._in_path = in_path
        self._out_path = out_path
        self._lang = lang

    def run(self) -> None:
        try:
            pdf_engine.run_ocrmypdf(self._in_path, self._out_path, lang=self._lang)
            self.finished.emit(str(self._out_path))
        except pdf_engine.PdfEngineError as e:
            self.failed.emit(str(e))
