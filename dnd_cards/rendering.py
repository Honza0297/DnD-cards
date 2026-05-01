"""Card rendering engine.

Takes a Card + its CardTemplate and produces a QPixmap of the
fully composited card (artwork behind template, text on top).
"""

import os

from PyQt5.QtCore import Qt
from PyQt5.QtGui import (
    QPixmap, QPainter, QFont, QFontMetrics, QTransform, QPainterPath,
)

from dnd_cards.models import Card, CardTemplate, TextField


def render_card(card: Card, template: CardTemplate) -> QPixmap:
    """Render a complete card to a QPixmap at full template resolution."""
    template_pixmap = QPixmap(str(template.template_image))
    result = QPixmap(template.width, template.height)
    result.fill(Qt.transparent)

    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)

    _draw_artwork(painter, card, template)
    painter.drawPixmap(0, 0, template_pixmap)
    _draw_all_text(painter, card, template)

    painter.end()
    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _draw_artwork(painter: QPainter, card: Card, template: CardTemplate) -> None:
    """Draw the user's image behind the template, clipped to the image window."""
    if not card.image_path or not os.path.isfile(card.image_path):
        return
    img_pix = QPixmap(card.image_path)
    if img_pix.isNull():
        return

    painter.save()
    clip = QPainterPath()
    clip.addRect(template.image_rect)
    painter.setClipPath(clip)

    cx = template.image_rect.center().x() + card.image_offset_x
    cy = template.image_rect.center().y() + card.image_offset_y

    xform = QTransform()
    xform.translate(cx, cy)
    xform.rotate(card.image_rotation)
    xform.scale(card.image_scale, card.image_scale)
    xform.translate(-img_pix.width() / 2, -img_pix.height() / 2)

    painter.setTransform(xform)
    painter.drawPixmap(0, 0, img_pix)
    painter.restore()


def _draw_all_text(painter: QPainter, card: Card, template: CardTemplate) -> None:
    """Render every text field defined by the template."""
    for tf in template.text_fields:
        text = card.fields.get(tf.name, "")
        if not text:
            continue
        if tf.multiline:
            _draw_wrapped_text(painter, text, tf)
        else:
            _draw_shrinking_text(painter, text, tf)


def _to_pixel_font(font: QFont) -> QFont:
    """Convert a point-size font to pixel-size so rendering is DPI-independent."""
    f = QFont(font)
    pt = f.pointSize()
    if pt > 0:
        f.setPixelSize(pt)
    return f


def _draw_shrinking_text(painter: QPainter, text: str, tf: TextField) -> None:
    """Draw single-line text, shrinking the font until it fits the rect width."""
    font = _fit_font(text, tf.font, int(tf.rect.width()))
    painter.setFont(font)
    painter.setPen(tf.color)
    painter.drawText(tf.rect, tf.alignment, text)


def _draw_wrapped_text(
    painter: QPainter, text: str, tf: TextField, min_size: int = 8,
) -> None:
    """Draw word-wrapped text, shrinking the font until it fits the rect height."""
    font = _to_pixel_font(tf.font)
    while font.pixelSize() > min_size:
        fm = QFontMetrics(font)
        bound = fm.boundingRect(
            tf.rect.toRect(), Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop, text,
        )
        if bound.height() <= tf.rect.height():
            break
        font.setPixelSize(font.pixelSize() - 1)
    painter.setFont(font)
    painter.setPen(tf.color)
    painter.drawText(tf.rect, int(Qt.TextWordWrap) | int(tf.alignment), text)


def _fit_font(text: str, base_font: QFont, max_width: int, min_size: int = 8) -> QFont:
    """Return a copy of base_font shrunk until text fits within max_width."""
    font = _to_pixel_font(base_font)
    while font.pixelSize() > min_size:
        if QFontMetrics(font).horizontalAdvance(text) <= max_width:
            return font
        font.setPixelSize(font.pixelSize() - 1)
    return font
