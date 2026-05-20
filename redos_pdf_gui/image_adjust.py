"""Яркость, контраст и пресеты для растровых страниц (Pillow)."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageEnhance, ImageOps

try:
    import fitz
except ImportError:  # pragma: no cover
    fitz = None  # type: ignore


@dataclass(frozen=True)
class AdjustParams:
    """brightness/contrast — множители 1.0 = без изменений."""

    brightness: float = 1.0
    contrast: float = 1.0
    auto_contrast: bool = False

    @staticmethod
    def from_sliders(brightness_pct: int, contrast_pct: int) -> AdjustParams:
        """brightness_pct: −100…+100, contrast_pct: 50…200 (100 = 1.0)."""
        b = max(0.25, min(2.0, 1.0 + brightness_pct / 100.0))
        c = max(0.25, min(3.0, contrast_pct / 100.0))
        return AdjustParams(brightness=b, contrast=c, auto_contrast=False)


PRESET_SCAN = AdjustParams(brightness=1.08, contrast=1.25, auto_contrast=True)
PRESET_PHOTO = AdjustParams(brightness=1.0, contrast=1.12, auto_contrast=False)
PRESET_RESET = AdjustParams(brightness=1.0, contrast=1.0, auto_contrast=False)

PRESET_LABELS: dict[str, AdjustParams] = {
    "Сброс": PRESET_RESET,
    "Скан": PRESET_SCAN,
    "Фото": PRESET_PHOTO,
}


def pil_from_pixmap(pix: fitz.Pixmap) -> Image.Image:
    if pix.alpha:
        img = Image.frombytes("RGBA", (pix.width, pix.height), pix.samples)
        return img.convert("RGB")
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def adjust_pil_image(image: Image.Image, params: AdjustParams) -> Image.Image:
    img = image.convert("RGB")
    if params.auto_contrast:
        img = ImageOps.autocontrast(img, cutoff=1)
    if abs(params.brightness - 1.0) > 1e-6:
        img = ImageEnhance.Brightness(img).enhance(params.brightness)
    if abs(params.contrast - 1.0) > 1e-6:
        img = ImageEnhance.Contrast(img).enhance(params.contrast)
    return img


def pil_to_jpeg_bytes(image: Image.Image, *, quality: int = 88) -> bytes:
    buf = BytesIO()
    image.convert("RGB").save(buf, format="JPEG", quality=quality)
    return buf.getvalue()
