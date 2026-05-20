"""Панель предпросмотра и коррекции яркости/контраста."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from redos_pdf_gui.image_adjust import PRESET_LABELS, AdjustParams
from redos_pdf_gui.pdf_enhance import DEFAULT_OUTPUT_DPI, DEFAULT_PREVIEW_DPI


class PreviewPanel(QGroupBox):
    """Фазы A–C: превью, слайдеры, пресеты, сохранение копии и применение."""

    save_copy_requested = Signal()
    apply_current_requested = Signal()
    apply_selected_requested = Signal()
    apply_all_requested = Signal()
    adjustment_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Улучшение качества", parent)

        root = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(220)
        self._preview_label = QLabel("Откройте PDF и выберите страницу")
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._preview_label.setStyleSheet(
            "background: #e2e8f0; border-radius: 8px; color: #64748b; padding: 12px;"
        )
        scroll.setWidget(self._preview_label)
        root.addWidget(scroll)

        hint = QLabel(
            "Страницы станут растровыми. Для сканов это нормально; текст в PDF может перестать выделяться."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #64748b; font-size: 11px;")
        root.addWidget(hint)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Пресет:"))
        self._preset = QComboBox()
        self._preset.addItems(list(PRESET_LABELS.keys()))
        self._preset.currentTextChanged.connect(self._on_preset)
        preset_row.addWidget(self._preset, stretch=1)
        root.addLayout(preset_row)

        self._brightness = QSlider(Qt.Horizontal)
        self._brightness.setRange(-100, 100)
        self._brightness.setValue(0)
        self._brightness.valueChanged.connect(self._on_slider)
        root.addWidget(QLabel("Яркость"))
        root.addWidget(self._brightness)

        self._contrast = QSlider(Qt.Horizontal)
        self._contrast.setRange(50, 200)
        self._contrast.setValue(100)
        self._contrast.valueChanged.connect(self._on_slider)
        root.addWidget(QLabel("Контраст"))
        root.addWidget(self._contrast)

        dpi_row = QHBoxLayout()
        dpi_row.addWidget(QLabel("DPI при сохранении:"))
        self._output_dpi = QSpinBox()
        self._output_dpi.setRange(72, 300)
        self._output_dpi.setValue(DEFAULT_OUTPUT_DPI)
        self._output_dpi.setToolTip(f"Превью: {DEFAULT_PREVIEW_DPI} DPI")
        dpi_row.addWidget(self._output_dpi)
        dpi_row.addStretch()
        root.addLayout(dpi_row)

        btn_row = QHBoxLayout()
        self._btn_reset = QPushButton("Сброс")
        self._btn_reset.clicked.connect(self._reset_sliders)
        btn_row.addWidget(self._btn_reset)
        root.addLayout(btn_row)

        self._btn_save_copy = QPushButton("Сохранить копию с улучшением…")
        self._btn_save_copy.setObjectName("accent")
        self._btn_save_copy.clicked.connect(self.save_copy_requested.emit)
        root.addWidget(self._btn_save_copy)

        self._btn_apply_cur = QPushButton("Применить к текущей странице")
        self._btn_apply_cur.clicked.connect(self.apply_current_requested.emit)
        root.addWidget(self._btn_apply_cur)

        self._btn_apply_sel = QPushButton("К выбранным страницам")
        self._btn_apply_sel.clicked.connect(self.apply_selected_requested.emit)
        root.addWidget(self._btn_apply_sel)

        self._btn_apply_all = QPushButton("Ко всем страницам")
        self._btn_apply_all.clicked.connect(self.apply_all_requested.emit)
        root.addWidget(self._btn_apply_all)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(280)
        self._debounce.timeout.connect(self.adjustment_changed.emit)

        self.set_enabled(False)

    def set_enabled(self, enabled: bool) -> None:
        for w in (
            self._preset,
            self._brightness,
            self._contrast,
            self._output_dpi,
            self._btn_reset,
            self._btn_save_copy,
            self._btn_apply_cur,
            self._btn_apply_sel,
            self._btn_apply_all,
        ):
            w.setEnabled(enabled)

    def get_params(self) -> AdjustParams:
        base = AdjustParams.from_sliders(self._brightness.value(), self._contrast.value())
        name = self._preset.currentText()
        preset = PRESET_LABELS.get(name)
        if preset and name in ("Скан", "Фото") and self._sliders_match_preset(preset):
            return AdjustParams(
                brightness=base.brightness,
                contrast=base.contrast,
                auto_contrast=preset.auto_contrast,
            )
        return base

    def _sliders_match_preset(self, preset: AdjustParams) -> bool:
        b_pct = int(round((preset.brightness - 1.0) * 100))
        c_pct = int(round(preset.contrast * 100))
        return self._brightness.value() == b_pct and self._contrast.value() == c_pct

    def output_dpi(self) -> int:
        return self._output_dpi.value()

    def set_preview_image(self, image: QImage | None) -> None:
        if image is None or image.isNull():
            self._preview_label.setText("Нет превью")
            self._preview_label.setPixmap(QPixmap())
            return
        pix = QPixmap.fromImage(image)
        scaled = pix.scaled(
            self._preview_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self._preview_label.setPixmap(scaled)
        self._preview_label.setText("")

    def clear_preview(self) -> None:
        self._preview_label.setPixmap(QPixmap())
        self._preview_label.setText("Откройте PDF и выберите страницу")

    def _on_slider(self) -> None:
        self._preset.blockSignals(True)
        self._preset.setCurrentText("Сброс")
        self._preset.blockSignals(False)
        self._debounce.start()

    def _on_preset(self, name: str) -> None:
        preset = PRESET_LABELS.get(name)
        if not preset:
            return
        b_pct = int(round((preset.brightness - 1.0) * 100))
        c_pct = int(round(preset.contrast * 100))
        self._brightness.blockSignals(True)
        self._contrast.blockSignals(True)
        self._brightness.setValue(max(-100, min(100, b_pct)))
        self._contrast.setValue(max(50, min(200, c_pct)))
        self._brightness.blockSignals(False)
        self._contrast.blockSignals(False)
        self._debounce.start()

    def _reset_sliders(self) -> None:
        self._preset.setCurrentText("Сброс")
        self._brightness.setValue(0)
        self._contrast.setValue(100)
        self._debounce.start()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        pix = self._preview_label.pixmap()
        if pix and not pix.isNull():
            scaled = pix.scaled(
                self._preview_label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self._preview_label.setPixmap(scaled)
