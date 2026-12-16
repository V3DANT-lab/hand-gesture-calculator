"""Pillow-based text renderer for the hand-gesture calculator.

This module draws antialiased, TrueType text on top of an OpenCV BGR frame.
It deliberately avoids :func:`cv2.putText` for the results panel so that
equations render crisp and readable at large sizes.

The renderer also composites a semi-transparent dark panel behind the text for
contrast against the webcam feed.
"""

from __future__ import annotations

import os
from typing import Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Font discovery -- first match wins.
# ---------------------------------------------------------------------------
_BUILTIN_FONT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets",
    "font.ttf",
)

_CANDIDATE_FONT_PATHS: Tuple[str, ...] = (
    _BUILTIN_FONT_PATH,                                   # bundled assets/font.ttf
    "/System/Library/Fonts/Supplemental/Arial.ttf",       # macOS
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",    # Linux
    "C:\\Windows\\Fonts\\arial.ttf",                      # Windows
)

# RGBA colours used by the renderer.  Keeping them in one place makes it easy
# to tweak the palette without hunting through the code.
COLOR_PANEL = (0, 0, 0, 170)            # semi-transparent black
COLOR_OK = (255, 255, 255, 255)         # white for valid results
COLOR_GOOD = (120, 230, 120, 255)       # soft green for "good" results
COLOR_BAD = (255, 90, 90, 255)          # red for "undefined"


def find_font_path(explicit: Optional[str] = None) -> Optional[str]:
    """Return the path to a usable TrueType font.

    Lookup order (first existing file wins):

    1. The ``explicit`` argument, if provided and the file exists.
    2. ``assets/font.ttf`` bundled with the project.
    3. macOS ``/System/Library/Fonts/Supplemental/Arial.ttf``.
    4. Linux ``/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf``.
    5. Windows ``C:\\Windows\\Fonts\\arial.ttf``.

    Returns ``None`` when no candidate exists; callers should then fall back to
    :func:`PIL.ImageFont.load_default`.
    """
    if explicit and os.path.isfile(explicit):
        return explicit
    for candidate in _CANDIDATE_FONT_PATHS:
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def _load_font(font_path: Optional[str], size: int) -> ImageFont.ImageFont:
    """Load a TrueType font at ``size`` px, or PIL's default font as a fallback."""
    if font_path and os.path.isfile(font_path):
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            # File exists but PIL cannot parse it -- fall through to default.
            pass
    return ImageFont.load_default()


def _line_metrics(font: ImageFont.ImageFont, text: str) -> Tuple[int, int]:
    """Return ``(width, height)`` of ``text`` drawn with ``font``.

    Uses the modern Pillow >= 9.2 API (:meth:`getbbox`) when available, falling
    back to legacy :attr:`size` for older versions.
    """
    if hasattr(font, "getbbox"):
        try:
            bbox = font.getbbox(text)  # (left, top, right, bottom)
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
            if width > 0 and height > 0:
                return width, height
        except Exception:
            pass
    # Legacy fallback (e.g. for ImageFont.load_default()).
    if hasattr(font, "getsize"):  # pragma: no cover - Pillow < 10 removed this
        return font.getsize(text)
    return size_estimate(text)


def size_estimate(text: str) -> Tuple[int, int]:
    """Crude monospace-ish size estimate used only as a last resort."""
    # 6 px per char wide, 12 px tall -- good enough for the default bitmap font.
    return max(1, len(text) * 6), 12


def draw_text_pil(
    frame_bgr: np.ndarray,
    lines: Sequence[Sequence[object]],
    font_path: Optional[str],
    size: int = 44,
    position: str = "center",
    padding: int = 24,
    line_gap: int = 12,
) -> np.ndarray:
    """Draw a list of antialiased text lines on ``frame_bgr`` with Pillow.

    Parameters
    ----------
    frame_bgr:
        OpenCV BGR image (HxWx3, ``uint8``).  The frame is not mutated in place;
        a new array is returned.
    lines:
        Sequence of ``(text, colour)`` or ``(text,)`` tuples.  ``colour`` is a
        3- or 4-tuple; 3-tuples are promoted to RGBA with full opacity.
    font_path:
        Path returned by :func:`find_font_path`, or ``None`` to use the PIL
        default bitmap font.
    size:
        Font size in pixels (40-48 is the sweet spot for a 720p webcam feed).
    position:
        Where to anchor the panel.  ``"center"`` places it centred; ``"top"``
        anchors near the top; ``"results"`` is an alias for centered.
    padding:
        Internal padding of the dark panel around the text, in pixels.
    line_gap:
        Vertical gap between consecutive lines, in pixels.

    Returns
    -------
    np.ndarray
        A new BGR frame (same shape/dtype as ``frame_bgr``) with the text
        composited on top.
    """
    if frame_bgr is None:
        raise ValueError("frame_bgr must not be None")

    font = _load_font(font_path, size)

    # Normalise every line to (text, colour).
    normalised: List[Tuple[str, Tuple[int, int, int, int]]] = []
    for line in lines:
        if isinstance(line, str):
            text, colour = line, COLOR_OK
        else:
            seq = list(line)
            text = str(seq[0]) if seq else ""
            colour = seq[1] if len(seq) > 1 else COLOR_OK
            if len(colour) == 3:
                colour = tuple(colour) + (255,)  # type: ignore[assignment]
        normalised.append((text, colour))

    if not normalised:
        return frame_bgr.copy()

    # Measure every line to compute the panel size.
    metrics = [_line_metrics(font, text) for text, _ in normalised]
    text_width = max(w for w, _ in metrics)
    text_block_height = sum(h for _, h in metrics) + line_gap * (len(metrics) - 1)
    panel_w = text_width + 2 * padding
    panel_h = text_block_height + 2 * padding

    # Convert BGR -> RGB -> RGBA for Pillow drawing.
    frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(frame_rgb).convert("RGBA")
    overlay = Image.new("RGBA", pil_image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    img_w, img_h = pil_image.size
    if position == "top":
        panel_x = max(0, (img_w - panel_w) // 2)
        panel_y = max(0, int(img_h * 0.08))
    else:  # "center" / "results"
        panel_x = max(0, (img_w - panel_w) // 2)
        panel_y = max(0, (img_h - panel_h) // 2)

    # Draw the semi-transparent dark panel.
    draw.rectangle(
        [panel_x, panel_y, panel_x + panel_w, panel_y + panel_h],
        fill=COLOR_PANEL,
    )

    # Draw each line.  Vertical baseline is computed using the measured height
    # of *this* font (rather than an assumed constant) so glyphs do not overlap.
    y = panel_y + padding
    for (text, colour), (_, h) in zip(normalised, metrics):
        x = panel_x + padding
        # ``anchor="la"`` => left, ascender -- keeps text vertically centred in
        # its measured box.  Older Pillow without anchor support uses the
        # legacy ``(x, y)`` call.
        try:
            draw.text((x, y), text, font=font, fill=colour, anchor="la")
        except TypeError:  # pragma: no cover - very old Pillow
            draw.text((x, y), text, font=font, fill=colour)
        y += h + line_gap

    composited = Image.alpha_composite(pil_image, overlay).convert("RGB")
    out_bgr = cv2.cvtColor(np.array(composited), cv2.COLOR_RGB2BGR)

    # Preserve the input dtype (Pillow returns uint8 -- same as OpenCV).
    if out_bgr.dtype != frame_bgr.dtype:
        out_bgr = out_bgr.astype(frame_bgr.dtype)
    return out_bgr
