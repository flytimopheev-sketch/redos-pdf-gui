"""Стили интерфейса PDFtool."""

APP_QSS = """
QMainWindow, QWidget {
    background-color: #f1f5f9;
    color: #1e293b;
    font-size: 13px;
}
QLabel#appTitle {
    font-size: 22px;
    font-weight: 600;
    color: #2563eb;
    padding: 4px 0;
}
QLabel#pathLabel {
    color: #64748b;
    font-size: 12px;
    padding: 2px 0 8px 0;
}
QGroupBox {
    font-weight: 600;
    color: #475569;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    margin-top: 10px;
    padding: 14px 10px 10px 10px;
    background-color: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}
QListWidget {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}
QListWidget::item {
    padding: 6px 8px;
    border-radius: 4px;
}
QListWidget::item:selected {
    background-color: #dbeafe;
    color: #1e40af;
}
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 20px;
}
QPushButton:hover {
    background-color: #f8fafc;
    border-color: #93c5fd;
}
QPushButton:pressed {
    background-color: #e0e7ff;
}
QPushButton#accent {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    font-weight: 600;
}
QPushButton#accent:hover {
    background-color: #1d4ed8;
}
QMenuBar {
    background: #ffffff;
    border-bottom: 1px solid #e2e8f0;
}
QMenuBar::item:selected {
    background: #eff6ff;
}
"""
