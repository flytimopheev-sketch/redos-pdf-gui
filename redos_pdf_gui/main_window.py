"""Главное окно приложения."""

from __future__ import annotations

from pathlib import Path

import fitz
from PySide6.QtCore import Qt, QThread
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from redos_pdf_gui import pdf_engine
from redos_pdf_gui.workers import OcrWorker


def _selected_rows(list_widget: QListWidget) -> list[int]:
    return sorted({i.row() for i in list_widget.selectedIndexes()})


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("РЕД ОС PDF — разделение, поворот, извлечение")
        self.resize(960, 640)

        self._doc: fitz.Document | None = None
        self._doc_path: Path | None = None
        self._page_order: list[int] = []
        self._ocr_thread: QThread | None = None

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self._path_label = QLabel("Файл не открыт")
        self._path_label.setWordWrap(True)
        layout.addWidget(self._path_label)

        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter, stretch=1)

        left = QWidget()
        left_l = QVBoxLayout(left)
        left_l.addWidget(QLabel("Страницы (порядок можно менять кнопками):"))
        self._list = QListWidget()
        self._list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        left_l.addWidget(self._list)
        row_btns = QHBoxLayout()
        self._btn_up = QPushButton("Вверх")
        self._btn_down = QPushButton("Вниз")
        self._btn_apply_order = QPushButton("Применить порядок")
        row_btns.addWidget(self._btn_up)
        row_btns.addWidget(self._btn_down)
        row_btns.addWidget(self._btn_apply_order)
        left_l.addLayout(row_btns)
        splitter.addWidget(left)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.addWidget(self._build_ops_group())
        splitter.addWidget(right)
        splitter.setSizes([420, 520])

        self._wire_actions()
        self._wire_buttons()

    def _build_ops_group(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("Операции с текущим документом:"))

        b1 = QHBoxLayout()
        self._btn_rot_l = QPushButton("Поворот −90°")
        self._btn_rot_r = QPushButton("Поворот +90°")
        b1.addWidget(self._btn_rot_l)
        b1.addWidget(self._btn_rot_r)
        v.addLayout(b1)

        b2 = QHBoxLayout()
        self._btn_del = QPushButton("Удалить выбранные")
        self._btn_ext = QPushButton("Извлечь выбранные в новый PDF…")
        b2.addWidget(self._btn_del)
        b2.addWidget(self._btn_ext)
        v.addLayout(b2)

        b3 = QHBoxLayout()
        self._btn_split_each = QPushButton("Разделить по страницам…")
        self._btn_split_range = QPushButton("Разделить по диапазону…")
        b3.addWidget(self._btn_split_each)
        b3.addWidget(self._btn_split_range)
        v.addLayout(b3)

        b4 = QHBoxLayout()
        self._btn_pdf2img = QPushButton("PDF → изображения…")
        self._btn_ocr = QPushButton("OCR (ocrmypdf)…")
        b4.addWidget(self._btn_pdf2img)
        b4.addWidget(self._btn_ocr)
        v.addLayout(b4)

        v.addWidget(QLabel("Создать PDF из изображений:"))
        self._btn_img2pdf = QPushButton("Изображения → PDF…")
        v.addWidget(self._btn_img2pdf)

        v.addWidget(QLabel("Упорядочить PDF в каталоге:"))
        b5 = QHBoxLayout()
        self._btn_org_name = QPushButton("По имени → sorted_pdfs")
        self._btn_org_mtime = QPushButton("По дате → sorted_pdfs")
        b5.addWidget(self._btn_org_name)
        b5.addWidget(self._btn_org_mtime)
        v.addLayout(b5)

        v.addStretch()
        return w

    def _wire_actions(self) -> None:
        mb = self.menuBar()
        file_menu = mb.addMenu("Файл")

        act_open = QAction("Открыть PDF…", self)
        act_open.setShortcut(QKeySequence.Open)
        act_open.triggered.connect(self._open_pdf)
        file_menu.addAction(act_open)

        act_save = QAction("Сохранить", self)
        act_save.setShortcut(QKeySequence.Save)
        act_save.triggered.connect(self._save_pdf)
        file_menu.addAction(act_save)

        act_save_as = QAction("Сохранить как…", self)
        act_save_as.setShortcut(QKeySequence.SaveAs)
        act_save_as.triggered.connect(self._save_pdf_as)
        file_menu.addAction(act_save_as)

        file_menu.addSeparator()
        act_quit = QAction("Выход", self)
        act_quit.setShortcut(QKeySequence.Quit)
        act_quit.triggered.connect(QApplication.quit)
        file_menu.addAction(act_quit)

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
        self._btn_ocr.clicked.connect(self._run_ocr)
        self._btn_img2pdf.clicked.connect(self._images_to_pdf)
        self._btn_org_name.clicked.connect(lambda: self._organize("name"))
        self._btn_org_mtime.clicked.connect(lambda: self._organize("mtime"))

    def _require_doc(self) -> fitz.Document:
        if self._doc is None:
            raise pdf_engine.PdfEngineError("Сначала откройте PDF.")
        return self._doc

    def _refresh_list(self) -> None:
        self._list.clear()
        doc = self._doc
        if not doc:
            self._page_order = []
            return
        if not self._page_order or len(self._page_order) != len(doc):
            self._page_order = list(range(len(doc)))
        for pos, page_idx in enumerate(self._page_order):
            rot = doc.load_page(page_idx).rotation
            item = QListWidgetItem(f"{pos + 1}. → стр. {page_idx + 1} (↻{rot}°)")
            item.setData(Qt.UserRole, page_idx)
            self._list.addItem(item)

    def open_pdf_path(self, path: str) -> bool:
        """Открыть PDF по пути (для ярлыка / ассоциации application/pdf)."""
        try:
            doc = pdf_engine.open_document(path)
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))
            return False
        if self._doc:
            self._doc.close()
        self._doc = doc
        self._doc_path = Path(path)
        self._page_order = list(range(len(doc)))
        self._path_label.setText(str(self._doc_path))
        self._refresh_list()
        return True

    def _open_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Открыть PDF", "", "PDF (*.pdf)")
        if not path:
            return
        self.open_pdf_path(path)

    def _save_pdf(self) -> None:
        if not self._doc or not self._doc_path:
            self._save_pdf_as()
            return
        try:
            pdf_engine.save_document(self._doc, self._doc_path)
            QMessageBox.information(self, "Готово", "Файл сохранён.")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _save_pdf_as(self) -> None:
        if not self._doc:
            QMessageBox.information(self, "Нет данных", "Откройте PDF.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить PDF", "", "PDF (*.pdf)")
        if not path:
            return
        p = Path(path)
        try:
            pdf_engine.save_document(self._doc, p)
            self._doc_path = p
            self._path_label.setText(str(p))
            QMessageBox.information(self, "Готово", "Сохранено.")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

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
        for r in rows:
            if r > 0:
                self._list.item(r - 1).setSelected(True)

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
            QMessageBox.warning(self, "Ошибка", str(e))
            return
        self._doc.close()
        self._doc = new_doc
        self._page_order = list(range(len(new_doc)))
        self._refresh_list()
        QMessageBox.information(self, "Готово", "Порядок страниц применён к документу.")

    def _rotate(self, deg: int) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "Нет данных", str(e))
            return
        rows = _selected_rows(self._list)
        if not rows:
            QMessageBox.information(self, "Выбор", "Выберите страницы в списке.")
            return
        phys = [self._page_order[r] for r in rows]
        try:
            pdf_engine.rotate_pages(doc, phys, deg)
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))
            return
        self._refresh_list()

    def _delete_selected(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "Нет данных", str(e))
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
            QMessageBox.information(self, "Нет данных", str(e))
            return
        rows = _selected_rows(self._list)
        if not rows:
            return
        phys = sorted({self._page_order[r] for r in rows})
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить выделение", "", "PDF (*.pdf)")
        if not path:
            return
        try:
            part = pdf_engine.extract_pages(doc, phys)
            pdf_engine.save_document(part, path)
            part.close()
            QMessageBox.information(self, "Готово", f"Сохранено: {path}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _split_each(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "Нет данных", str(e))
            return
        out_dir = QFileDialog.getExistingDirectory(self, "Каталог для файлов по страницам")
        if not out_dir:
            return
        base = self._doc_path.name if self._doc_path else "document.pdf"
        try:
            paths = pdf_engine.split_each_page(doc, Path(out_dir), base)
            QMessageBox.information(self, "Готово", f"Создано файлов: {len(paths)}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _split_range(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "Нет данных", str(e))
            return
        n = len(doc)
        a, ok1 = QInputDialog.getInt(self, "Диапазон", f"Начальная страница (1–{n}):", 1, 1, n)
        if not ok1:
            return
        b, ok2 = QInputDialog.getInt(self, "Диапазон", f"Конечная страница включительно (1–{n}):", n, 1, n)
        if not ok2 or b < a:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить диапазон", "", "PDF (*.pdf)")
        if not path:
            return
        try:
            part = pdf_engine.extract_pages(doc, list(range(a - 1, b)))
            pdf_engine.save_document(part, path)
            part.close()
            QMessageBox.information(self, "Готово", f"Сохранено: {path}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _pdf_to_images(self) -> None:
        try:
            doc = self._require_doc()
        except pdf_engine.PdfEngineError as e:
            QMessageBox.information(self, "Нет данных", str(e))
            return
        out_dir = QFileDialog.getExistingDirectory(self, "Каталог для изображений")
        if not out_dir:
            return
        dpi, ok = QInputDialog.getInt(self, "DPI", "Разрешение (DPI):", 150, 72, 600)
        if not ok:
            return
        try:
            paths = pdf_engine.pdf_to_images(doc, Path(out_dir), dpi=dpi, fmt="png")
            QMessageBox.information(self, "Готово", f"Сохранено файлов: {len(paths)}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _run_ocr(self) -> None:
        if not self._doc_path or not self._doc_path.is_file():
            QMessageBox.information(self, "OCR", "Сначала откройте и сохраните PDF на диск.")
            return
        out, _ = QFileDialog.getSaveFileName(self, "OCR: сохранить как", "", "PDF (*.pdf)")
        if not out:
            return
        if self._ocr_thread and self._ocr_thread.isRunning():
            QMessageBox.information(self, "OCR", "Уже выполняется.")
            return
        # сохранить текущие правки во временный файл для OCR входа
        tmp = self._doc_path.parent / f".{self._doc_path.stem}_ocr_in.pdf"
        try:
            pdf_engine.save_document(self._doc, tmp)
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))
            return

        self._ocr_thread = QThread()
        worker = OcrWorker(tmp, Path(out))
        worker.moveToThread(self._ocr_thread)
        self._ocr_thread.started.connect(worker.run)
        worker.finished.connect(self._ocr_thread.quit)
        worker.finished.connect(worker.deleteLater)
        self._ocr_thread.finished.connect(self._ocr_thread.deleteLater)
        worker.finished.connect(lambda p: self._on_ocr_done(p, tmp))
        worker.failed.connect(self._ocr_thread.quit)
        worker.failed.connect(worker.deleteLater)
        worker.failed.connect(lambda msg: self._on_ocr_fail(msg, tmp))
        self._ocr_thread.start()

    def _on_ocr_done(self, out_path: str, tmp: Path) -> None:
        tmp.unlink(missing_ok=True)
        QMessageBox.information(self, "OCR", f"Готово: {out_path}")
        try:
            if self._doc:
                self._doc.close()
            self._doc = pdf_engine.open_document(out_path)
            self._doc_path = Path(out_path)
            self._path_label.setText(out_path)
            self._page_order = list(range(len(self._doc)))
            self._refresh_list()
        except pdf_engine.PdfEngineError:
            pass

    def _on_ocr_fail(self, msg: str, tmp: Path) -> None:
        tmp.unlink(missing_ok=True)
        QMessageBox.warning(self, "OCR", msg)

    def _images_to_pdf(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Изображения",
            "",
            "Изображения (*.png *.jpg *.jpeg *.bmp *.tif *.tiff);;Все файлы (*)",
        )
        if not paths:
            return
        out, _ = QFileDialog.getSaveFileName(self, "Сохранить PDF", "", "PDF (*.pdf)")
        if not out:
            return
        try:
            pdf_engine.images_to_pdf(paths, out)
            QMessageBox.information(self, "Готово", f"Создан: {out}")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _organize(self, sort_by: str) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Каталог с PDF")
        if not folder:
            return
        try:
            paths = pdf_engine.organize_pdfs(Path(folder), sort_by=sort_by)
            QMessageBox.information(self, "Готово", f"Скопировано: {len(paths)} в sorted_pdfs")
        except pdf_engine.PdfEngineError as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._doc:
            self._doc.close()
            self._doc = None
        super().closeEvent(event)
