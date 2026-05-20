"""Главное окно PDFtool."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import fitz
from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from redos_pdf_gui import pdf_engine
from redos_pdf_gui.pdf_enhance import apply_enhancements_inplace
from redos_pdf_gui.preview_panel import PreviewPanel
from redos_pdf_gui.theme import APP_QSS
from redos_pdf_gui.workers import ApplyEnhanceWorker, PreviewRenderWorker


def _selected_rows(list_widget: QListWidget) -> list[int]:
    return sorted({i.row() for i in list_widget.selectedIndexes()})


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PDFtool")
        self.resize(1120, 640)
        self.setStyleSheet(APP_QSS)

        self._doc: fitz.Document | None = None
        self._doc_path: Path | None = None
        self._page_order: list[int] = []
        self._preview_row: int = 0
        self._preview_token: int = 0
        self._preview_thread: QThread | None = None
        self._apply_thread: QThread | None = None
        self._progress: QProgressDialog | None = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 12, 16, 16)
        root.setSpacing(8)

        title = QLabel("PDFtool")
        title.setObjectName("appTitle")
        root.addWidget(title)

        self._path_label = QLabel("Документ не открыт")
        self._path_label.setObjectName("pathLabel")
        self._path_label.setWordWrap(True)
        root.addWidget(self._path_label)

        open_row = QHBoxLayout()
        btn_open = QPushButton("Открыть PDF…")
        btn_open.setObjectName("accent")
        btn_open.clicked.connect(self._open_pdf)
        btn_merge = QPushButton("Объединить PDF…")
        btn_merge.clicked.connect(self._merge_pdfs)
        open_row.addWidget(btn_open)
        open_row.addWidget(btn_merge)
        open_row.addStretch()
        root.addLayout(open_row)

        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter, stretch=1)

        pages_box = QGroupBox("Страницы")
        pages_l = QVBoxLayout(pages_box)
        self._list = QListWidget()
        self._list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self._list.currentRowChanged.connect(self._on_page_row_changed)
        pages_l.addWidget(self._list)
        nav = QHBoxLayout()
        self._btn_up = QPushButton("↑")
        self._btn_down = QPushButton("↓")
        self._btn_apply_order = QPushButton("Применить порядок")
        nav.addWidget(self._btn_up)
        nav.addWidget(self._btn_down)
        nav.addWidget(self._btn_apply_order)
        pages_l.addLayout(nav)
        splitter.addWidget(pages_box)

        self._preview = PreviewPanel()
        self._preview.set_enabled(False)
        self._preview.adjustment_changed.connect(self._schedule_preview)
        self._preview.save_copy_requested.connect(self._enhance_save_copy)
        self._preview.apply_current_requested.connect(self._enhance_apply_current)
        self._preview.apply_selected_requested.connect(self._enhance_apply_selected)
        self._preview.apply_all_requested.connect(self._enhance_apply_all)
        splitter.addWidget(self._preview)

        ops = QWidget()
        ops_l = QVBoxLayout(ops)
        ops_l.setContentsMargins(0, 0, 0, 0)
        ops_l.addWidget(self._group_pages())
        ops_l.addWidget(self._group_split())
        ops_l.addWidget(self._group_convert())
        ops_l.addStretch()
        splitter.addWidget(ops)
        splitter.setSizes([240, 420, 320])

        self._wire_actions()
        self._wire_buttons()

    def _group_pages(self) -> QGroupBox:
        box = QGroupBox("Страницы документа")
        v = QVBoxLayout(box)
        row1 = QHBoxLayout()
        self._btn_rot_l = QPushButton("↺ −90°")
        self._btn_rot_r = QPushButton("↻ +90°")
        row1.addWidget(self._btn_rot_l)
        row1.addWidget(self._btn_rot_r)
        v.addLayout(row1)
        self._btn_del = QPushButton("Удалить выбранные")
        self._btn_ext = QPushButton("Извлечь в новый PDF…")
        v.addWidget(self._btn_del)
        v.addWidget(self._btn_ext)
        return box

    def _group_split(self) -> QGroupBox:
        box = QGroupBox("Разделение")
        v = QVBoxLayout(box)
        self._btn_split_each = QPushButton("По одной странице в файл…")
        self._btn_split_range = QPushButton("Диапазон страниц…")
        v.addWidget(self._btn_split_each)
        v.addWidget(self._btn_split_range)
        return box

    def _group_convert(self) -> QGroupBox:
        box = QGroupBox("Конвертация и файлы")
        v = QVBoxLayout(box)
        self._btn_pdf2img = QPushButton("PDF → изображения…")
        self._btn_img2pdf = QPushButton("Изображения → PDF…")
        self._btn_org = QPushButton("Упорядочить PDF в папке…")
        v.addWidget(self._btn_pdf2img)
        v.addWidget(self._btn_img2pdf)
        v.addWidget(self._btn_org)
        return box

    def _wire_actions(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        for label, slot, shortcut in (
            ("Открыть…", self._open_pdf, QKeySequence.Open),
            ("Объединить PDF…", self._merge_pdfs, None),
            ("Сохранить", self._save_pdf, QKeySequence.Save),
            ("Сохранить как…", self._save_pdf_as, QKeySequence.SaveAs),
        ):
            act = QAction(label, self)
            if shortcut:
                act.setShortcut(shortcut)
            act.triggered.connect(slot)
            file_menu.addAction(act)
        file_menu.addSeparator()
        quit_act = QAction("Выход", self)
        quit_act.setShortcut(QKeySequence.Quit)
        quit_act.triggered.connect(QApplication.quit)
        file_menu.addAction(quit_act)

    def _wire_buttons(self) -> None:
        self._btn_up.clicked.connect(self._move_up)
        self._btn_down.clicked.connect(self._move_down)
        self._btn_apply_order.clicked.connect(self._apply_order)
        self._btn_rot_l.clicked.connect(lambda: self._rotate(-90))
        self._btn_rot_r.clicked.connect(lambda: self._rotate(90))
        self._btn_del.clicked.connect(self._delete_selected)
        self._btn_ext.clicked.connect(self._extract_selected)
        self._btn_split_each.clicked.connect(self._split_each)
        self._btn_split_range.clicked.connect(self._split_range)
        self._btn_pdf2img.clicked.connect(self._pdf_to_images)
        self._btn_img2pdf.clicked.connect(self._images_to_pdf)
        self._btn_org.clicked.connect(self._organize_pdfs)

    def _physical_page_index(self) -> int | None:
        if not self._doc or not self._page_order:
            return None
        row = self._list.currentRow()
        if row < 0:
            row = 0
        if row >= len(self._page_order):
            return None
        return self._page_order[row]

    def _on_page_row_changed(self, row: int) -> None:
        self._preview_row = max(0, row)
        self._schedule_preview()

    def _on_preview_image(self, image, token: int) -> None:
        if token != self._preview_token:
            return
        self._preview.set_preview_image(image)

    def _schedule_preview(self) -> None:
        if not self._doc:
            self._preview.clear_preview()
            return
        page_idx = self._physical_page_index()
        if page_idx is None:
            return
        self._preview_token += 1
        token = self._preview_token
        self._preview_thread = QThread()
        worker = PreviewRenderWorker(
            self._doc,
            page_idx,
            self._preview.get_params(),
        )
        worker.moveToThread(self._preview_thread)
        self._preview_thread.started.connect(worker.run)
        worker.finished.connect(self._preview_thread.quit)
        worker.finished.connect(
            lambda img, t=token: self._on_preview_image(img, t),
        )
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(self._preview_thread.quit)
        worker.failed.connect(lambda m: QMessageBox.warning(self, "PDFtool", m))
        worker.failed.connect(worker.deleteLater)
        self._preview_thread.finished.connect(self._preview_thread.deleteLater)
        self._preview_thread.start()

    def _flush_doc_to_disk(self) -> Path:
        if not self._doc:
            raise pdf_engine.PdfEngineError("Нет открытого документа.")
        if self._doc_path:
            pdf_engine.save_document(self._doc, self._doc_path)
            return self._doc_path
        fd, name = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        path = Path(name)
        pdf_engine.save_document(self._doc, path)
        return path

    def _enhance_save_copy(self) -> None:
        indices = self._resolve_enhance_indices(selected_only=True)
        if indices is None:
            return
        out, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить копию с улучшением",
            "",
            "PDF (*.pdf)",
        )
        if not out:
            return
        self._run_enhance_worker(indices, Path(out), inplace=False)

    def _enhance_apply_current(self) -> None:
        idx = self._physical_page_index()
        if idx is None:
            QMessageBox.information(self, "PDFtool", "Выберите страницу.")
            return
        if not self._confirm_raster_warning(1):
            return
        try:
            apply_enhancements_inplace(
                self._require_doc(),
                [idx],
                self._preview.get_params(),
                output_dpi=self._preview.output_dpi(),
            )
            self._schedule_preview()
            QMessageBox.information(self, "PDFtool", "Текущая страница обновлена.")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _enhance_apply_selected(self) -> None:
        indices = self._resolve_enhance_indices(selected_only=True)
        if indices is None:
            return
        if not self._confirm_raster_warning(len(indices)):
            return
        if QMessageBox.question(
            self,
            "PDFtool",
            "Заменить выбранные страницы в открытом файле?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        self._run_enhance_worker(indices, self._doc_path, inplace=True)

    def _enhance_apply_all(self) -> None:
        if not self._doc:
            return
        indices = list(range(len(self._doc)))
        if not self._confirm_raster_warning(len(indices)):
            return
        if QMessageBox.question(
            self,
            "PDFtool",
            "Заменить все страницы в открытом файле? Это может занять время.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        self._run_enhance_worker(indices, self._doc_path, inplace=True)

    def _resolve_enhance_indices(self, *, selected_only: bool) -> list[int] | None:
        if not self._doc:
            QMessageBox.information(self, "PDFtool", "Откройте PDF.")
            return None
        if selected_only:
            rows = _selected_rows(self._list)
            if not rows:
                cur = self._list.currentRow()
                if cur < 0:
                    QMessageBox.information(self, "PDFtool", "Выберите страницы в списке.")
                    return None
                rows = [cur]
            return sorted({self._page_order[r] for r in rows if r < len(self._page_order)})
        return list(range(len(self._doc)))

    def _confirm_raster_warning(self, count: int) -> bool:
        return (
            QMessageBox.question(
                self,
                "PDFtool",
                f"Будет обработано страниц: {count}.\n"
                "Страницы станут изображениями (текст нельзя будет выделять). Продолжить?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        )

    def _run_enhance_worker(
        self,
        indices: list[int],
        out_path: Path | None,
        *,
        inplace: bool,
    ) -> None:
        if self._apply_thread and self._apply_thread.isRunning():
            QMessageBox.information(self, "PDFtool", "Уже выполняется обработка.")
            return
        try:
            work_path = self._flush_doc_to_disk()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))
            return

        save_to = out_path if not inplace else (self._doc_path or work_path)

        self._progress = QProgressDialog("Улучшение страниц…", "Отмена", 0, len(indices), self)
        self._progress.setWindowModality(Qt.WindowModal)
        self._progress.setMinimumDuration(0)

        self._apply_thread = QThread()
        worker = ApplyEnhanceWorker(
            work_path,
            save_to,
            indices,
            self._preview.get_params(),
            inplace=inplace,
            output_dpi=self._preview.output_dpi(),
        )
        worker.moveToThread(self._apply_thread)
        self._apply_thread.started.connect(worker.run)
        worker.progress.connect(self._on_enhance_progress)
        worker.finished.connect(self._on_enhance_done)
        worker.failed.connect(self._on_enhance_fail)
        worker.finished.connect(self._apply_thread.quit)
        worker.failed.connect(self._apply_thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        self._apply_thread.finished.connect(self._apply_thread.deleteLater)
        self._apply_thread.start()

    def _on_enhance_progress(self, current: int, total: int) -> None:
        if self._progress:
            self._progress.setMaximum(total)
            self._progress.setValue(current)

    def _on_enhance_done(self, path: str) -> None:
        if self._progress:
            self._progress.close()
            self._progress = None
        if self._doc_path and Path(path).resolve() == self._doc_path.resolve():
            self.open_pdf_path(path)
        QMessageBox.information(self, "PDFtool", f"Готово:\n{path}")

    def _on_enhance_fail(self, msg: str) -> None:
        if self._progress:
            self._progress.close()
            self._progress = None
        QMessageBox.warning(self, "PDFtool", msg)

    def _require_doc(self) -> fitz.Document:
        if self._doc is None:
            raise pdf_engine.PdfEngineError("Сначала откройте PDF.")
        return self._doc

    def _refresh_list(self) -> None:
        self._list.clear()
        doc = self._doc
        if not doc:
            self._page_order = []
            self._preview.set_enabled(False)
            self._preview.clear_preview()
            return
        self._preview.set_enabled(True)
        if not self._page_order or len(self._page_order) != len(doc):
            self._page_order = list(range(len(doc)))
        for pos, page_idx in enumerate(self._page_order):
            rot = doc.load_page(page_idx).rotation
            item = QListWidgetItem(f"{pos + 1}. Стр. {page_idx + 1}  ·  {rot}°")
            item.setData(Qt.UserRole, page_idx)
            self._list.addItem(item)
        if self._list.count() > 0 and self._list.currentRow() < 0:
            self._list.setCurrentRow(0)
        self._schedule_preview()

    def open_pdf_path(self, path: str) -> bool:
        try:
            doc = pdf_engine.open_document(path)
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))
            return False
        if self._doc:
            self._doc.close()
        self._doc = doc
        self._doc_path = Path(path)
        self._page_order = list(range(len(doc)))
        self._path_label.setText(self._doc_path.name)
        self._refresh_list()
        return True

    def _open_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Открыть PDF", "", "PDF (*.pdf)")
        if path:
            self.open_pdf_path(path)

    def _merge_pdfs(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Объединить PDF",
            "",
            "PDF (*.pdf)",
        )
        if len(paths) < 2:
            if paths:
                QMessageBox.information(
                    self,
                    "PDFtool",
                    "Выберите минимум два PDF для объединения.",
                )
            return
        out, _ = QFileDialog.getSaveFileName(self, "Сохранить объединённый PDF", "", "PDF (*.pdf)")
        if not out:
            return
        try:
            pdf_engine.merge_pdfs(paths, out)
            QMessageBox.information(
                self,
                "PDFtool",
                f"Объединено файлов: {len(paths)}\n{out}",
            )
            if QMessageBox.question(
                self,
                "PDFtool",
                "Открыть объединённый файл?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            ) == QMessageBox.Yes:
                self.open_pdf_path(out)
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _save_pdf(self) -> None:
        if not self._doc or not self._doc_path:
            self._save_pdf_as()
            return
        try:
            pdf_engine.save_document(self._doc, self._doc_path)
            QMessageBox.information(self, "PDFtool", "Сохранено.")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _save_pdf_as(self) -> None:
        if not self._doc:
            QMessageBox.information(self, "PDFtool", "Откройте PDF.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить как", "", "PDF (*.pdf)")
        if not path:
            return
        try:
            pdf_engine.save_document(self._doc, path)
            self._doc_path = Path(path)
            self._path_label.setText(self._doc_path.name)
            QMessageBox.information(self, "PDFtool", "Сохранено.")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _move_up(self) -> None:
        rows = _selected_rows(self._list)
        if not rows or not self._page_order:
            return
        for r in rows:
            if r > 0:
                self._page_order[r], self._page_order[r - 1] = (
                    self._page_order[r - 1],
                    self._page_order[r],
                )
        self._refresh_list()

    def _move_down(self) -> None:
        rows = _selected_rows(self._list)
        if not rows or not self._page_order:
            return
        for r in reversed(rows):
            if r < len(self._page_order) - 1:
                self._page_order[r], self._page_order[r + 1] = (
                    self._page_order[r + 1],
                    self._page_order[r],
                )
        self._refresh_list()

    def _apply_order(self) -> None:
        if not self._doc:
            return
        try:
            new_doc = pdf_engine.reorder_pages(self._doc, self._page_order)
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))
            return
        self._doc.close()
        self._doc = new_doc
        self._page_order = list(range(len(new_doc)))
        self._refresh_list()

    def _rotate(self, deg: int) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "PDFtool", str(e))
            return
        rows = _selected_rows(self._list)
        if not rows:
            QMessageBox.information(self, "PDFtool", "Выберите страницы в списке.")
            return
        phys = [self._page_order[r] for r in rows]
        try:
            pdf_engine.rotate_pages(doc, phys, deg)
            self._refresh_list()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _delete_selected(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "PDFtool", str(e))
            return
        rows = _selected_rows(self._list)
        if not rows:
            return
        phys = sorted({self._page_order[r] for r in rows}, reverse=True)
        pdf_engine.delete_pages(doc, phys)
        self._page_order = list(range(len(doc)))
        self._refresh_list()

    def _extract_selected(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "PDFtool", str(e))
            return
        rows = _selected_rows(self._list)
        if not rows:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Извлечь страницы", "", "PDF (*.pdf)")
        if not path:
            return
        try:
            part = pdf_engine.extract_pages(doc, sorted({self._page_order[r] for r in rows}))
            pdf_engine.save_document(part, path)
            part.close()
            QMessageBox.information(self, "PDFtool", f"Сохранено:\n{path}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _split_each(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "PDFtool", str(e))
            return
        out_dir = QFileDialog.getExistingDirectory(self, "Папка для файлов")
        if not out_dir:
            return
        base = self._doc_path.name if self._doc_path else "document.pdf"
        try:
            n = len(pdf_engine.split_each_page(doc, Path(out_dir), base))
            QMessageBox.information(self, "PDFtool", f"Создано файлов: {n}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _split_range(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "PDFtool", str(e))
            return
        n = len(doc)
        a, ok1 = QInputDialog.getInt(self, "PDFtool", f"С (1–{n}):", 1, 1, n)
        if not ok1:
            return
        b, ok2 = QInputDialog.getInt(self, "PDFtool", f"По (1–{n}):", n, 1, n)
        if not ok2 or b < a:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить диапазон", "", "PDF (*.pdf)")
        if not path:
            return
        try:
            part = pdf_engine.extract_pages(doc, list(range(a - 1, b)))
            pdf_engine.save_document(part, path)
            part.close()
            QMessageBox.information(self, "PDFtool", f"Сохранено:\n{path}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _pdf_to_images(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "PDFtool", str(e))
            return
        out_dir = QFileDialog.getExistingDirectory(self, "Папка для изображений")
        if not out_dir:
            return
        dpi, ok = QInputDialog.getInt(self, "PDFtool", "DPI:", 150, 72, 600)
        if not ok:
            return
        try:
            n = len(pdf_engine.pdf_to_images(doc, Path(out_dir), dpi=dpi))
            QMessageBox.information(self, "PDFtool", f"Сохранено: {n} файлов")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _images_to_pdf(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Изображения",
            "",
            "Изображения (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        )
        if not paths:
            return
        out, _ = QFileDialog.getSaveFileName(self, "Сохранить PDF", "", "PDF (*.pdf)")
        if not out:
            return
        try:
            pdf_engine.images_to_pdf(paths, out)
            QMessageBox.information(self, "PDFtool", f"Создан:\n{out}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def _organize_pdfs(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Папка с PDF")
        if not folder:
            return
        items = ["По имени", "По дате"]
        choice, ok = QInputDialog.getItem(
            self,
            "PDFtool",
            "Сортировка:",
            items,
            0,
            False,
        )
        if not ok:
            return
        sort_by = "mtime" if choice == items[1] else "name"
        try:
            n = len(pdf_engine.organize_pdfs(Path(folder), sort_by=sort_by))
            QMessageBox.information(self, "PDFtool", f"Скопировано в sorted_pdfs: {n}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "PDFtool", str(e))

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._doc:
            self._doc.close()
            self._doc = None
        super().closeEvent(event)
