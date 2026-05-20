"""Тесты коррекции изображений."""

from PIL import Image

from redos_pdf_gui.image_adjust import AdjustParams, PRESET_SCAN, adjust_pil_image


def test_adjust_increases_brightness() -> None:
    img = Image.new("RGB", (40, 40), color=(80, 80, 80))
    out = adjust_pil_image(img, AdjustParams(brightness=1.5, contrast=1.0))
    assert sum(out.getdata()[0]) > sum(img.getdata()[0])


def test_scan_preset_auto_contrast() -> None:
    img = Image.new("RGB", (60, 60), color=(200, 200, 200))
    out = adjust_pil_image(img, PRESET_SCAN)
    assert out.size == img.size
