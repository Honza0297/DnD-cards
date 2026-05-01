"""Reusable Qt widgets for the card editor.

CardPreview  — interactive card preview with drag-to-pan and scroll-to-zoom.
CardEditor   — full editing panel (preview + text fields + image controls).
               Rebuilds its controls dynamically when the template changes.
ExportDialog — lets the user pick which cards to export and in which format.
"""

import os
from pathlib import Path
from typing import Dict, List

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QLineEdit, QTextEdit, QGroupBox, QSlider,
    QDialog, QCheckBox, QScrollArea,
)
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QPixmap

from dnd_cards.models import Card, CardTemplate
from dnd_cards.rendering import render_card


# ---------------------------------------------------------------------------
# Interactive preview
# ---------------------------------------------------------------------------

PREVIEW_W, PREVIEW_H = 315, 440


class CardPreview(QLabel):
    """Card preview that supports mouse interaction for image positioning.

    - Scroll wheel over the image area zooms in/out.
    - Left-click drag in the image area pans the image.
    """

    image_changed = pyqtSignal()

    def __init__(self, card: Card, template: CardTemplate, parent=None):
        super().__init__(parent)
        self.card = card
        self.template = template
        self.setFixedSize(PREVIEW_W, PREVIEW_H)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("background: #333; border: 1px solid #555;")
        self.setCursor(Qt.ArrowCursor)
        self.setMouseTracking(True)

        self._dragging = False
        self._drag_start = QPointF()
        self._update_geometry()

    def set_card(self, card: Card, template: CardTemplate) -> None:
        """Point the preview at a different card/template pair."""
        self.card = card
        self.template = template
        self._update_geometry()

    def _update_geometry(self):
        self._scale_factor = PREVIEW_W / self.template.width
        ir = self.template.image_rect
        self._image_rect_preview = QRectF(
            ir.x() * self._scale_factor,
            ir.y() * self._scale_factor,
            ir.width() * self._scale_factor,
            ir.height() * self._scale_factor,
        )

    def _in_image_area(self, pos) -> bool:
        return self._image_rect_preview.contains(QPointF(pos.x(), pos.y()))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self._in_image_area(event.pos()):
            self._dragging = True
            self._drag_start = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            delta = event.pos() - self._drag_start
            self._drag_start = event.pos()
            self.card.image_offset_x += delta.x() / self._scale_factor
            self.card.image_offset_y += delta.y() / self._scale_factor
            self.image_changed.emit()
            event.accept()
        else:
            self.setCursor(
                Qt.OpenHandCursor if self._in_image_area(event.pos()) else Qt.ArrowCursor
            )
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self.setCursor(
                Qt.OpenHandCursor if self._in_image_area(event.pos()) else Qt.ArrowCursor
            )
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if self._in_image_area(event.pos()):
            step = 0.05 if event.angleDelta().y() > 0 else -0.05
            self.card.image_scale = max(0.05, self.card.image_scale + step)
            self.image_changed.emit()
            event.accept()
        else:
            super().wheelEvent(event)


# ---------------------------------------------------------------------------
# Card editor panel
# ---------------------------------------------------------------------------

def _clear_layout(layout):
    """Recursively remove all items from a layout."""
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()
        elif item.layout():
            _clear_layout(item.layout())


class CardEditor(QWidget):
    """Complete editing panel: preview on the left, controls on the right.

    The editor works on a Card object and its associated CardTemplate.
    Text fields are generated dynamically from the template definition,
    so adding a new template with different fields requires no editor changes.
    When the template changes, call set_template() to rebuild the controls.
    """

    card_changed = pyqtSignal()

    def __init__(self, card: Card, template: CardTemplate, parent=None):
        super().__init__(parent)
        self.card = card
        self.template = template
        self.current_file = None
        self._field_widgets: Dict[str, QWidget] = {}

        # Top-level layout: preview (left) + controls column (right)
        self._main_layout = QHBoxLayout(self)

        self.preview = CardPreview(self.card, self.template)
        self.preview.image_changed.connect(self._on_image_changed)
        self._main_layout.addWidget(self.preview)

        # The controls column is rebuilt when the template changes
        self._controls_layout = QVBoxLayout()
        self._main_layout.addLayout(self._controls_layout)

        self._build_controls()
        self._refresh_preview()

    def _build_controls(self):
        """(Re)build the right-hand controls column from the current template."""
        _clear_layout(self._controls_layout)
        self._field_widgets.clear()

        for tf in self.template.text_fields:
            if tf.multiline:
                self._controls_layout.addWidget(QLabel(f"{tf.label}:"))
                widget = QTextEdit()
                widget.setMaximumHeight(120)
                widget.textChanged.connect(
                    lambda w=widget, name=tf.name: self._set_field(name, w.toPlainText())
                )
                self._controls_layout.addWidget(widget)
            else:
                row = QHBoxLayout()
                lbl = QLabel(f"{tf.label}:")
                lbl.setFixedWidth(80)
                widget = QLineEdit()
                widget.setPlaceholderText(tf.label)
                widget.textChanged.connect(
                    lambda text, name=tf.name: self._set_field(name, text)
                )
                row.addWidget(lbl)
                row.addWidget(widget)
                self._controls_layout.addLayout(row)
            self._field_widgets[tf.name] = widget

        # Image controls
        img_grp = QGroupBox("Image")
        img_layout = QVBoxLayout(img_grp)

        btn_row = QHBoxLayout()
        self.btn_load_img = QPushButton("Load Image")
        self.btn_load_img.clicked.connect(self._load_image)
        self.btn_clear_img = QPushButton("Clear")
        self.btn_clear_img.clicked.connect(self._clear_image)
        btn_row.addWidget(self.btn_load_img)
        btn_row.addWidget(self.btn_clear_img)
        img_layout.addLayout(btn_row)

        self.img_path_label = QLabel("No image")
        self.img_path_label.setWordWrap(True)
        img_layout.addWidget(self.img_path_label)

        hint = QLabel("Scroll to zoom, drag to move")
        hint.setStyleSheet("color: #888; font-style: italic;")
        img_layout.addWidget(hint)

        rot_row = QHBoxLayout()
        rot_row.addWidget(QLabel("Rotate:"))
        self.rot_slider = QSlider(Qt.Horizontal)
        self.rot_slider.setRange(-180, 180)
        self.rot_slider.setValue(0)
        self.rot_slider.valueChanged.connect(self._rot_changed)
        self.rot_label = QLabel("0°")
        rot_row.addWidget(self.rot_slider)
        rot_row.addWidget(self.rot_label)
        img_layout.addLayout(rot_row)

        self._controls_layout.addWidget(img_grp)
        self._controls_layout.addStretch()

    # -- Template switching -------------------------------------------------

    def set_template(self, template: CardTemplate):
        """Switch to a different template, creating a new blank card."""
        self.template = template
        self.card = template.create_blank_card()
        self.current_file = None
        self.preview.set_card(self.card, template)
        self._build_controls()
        self._refresh_preview()
        self.card_changed.emit()

    # -- Field editing ------------------------------------------------------

    def _set_field(self, name: str, value: str):
        self.card.fields[name] = value
        self._refresh_preview()
        self.card_changed.emit()

    # -- Image controls -----------------------------------------------------

    def _on_image_changed(self):
        self._refresh_preview()
        self.card_changed.emit()

    def _load_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)"
        )
        if path:
            self.card.image_path = path
            self.img_path_label.setText(os.path.basename(path))
            self._auto_fit_image(path)
            self._refresh_preview()
            self.card_changed.emit()

    def _auto_fit_image(self, path: str):
        pix = QPixmap(path)
        if pix.isNull():
            return
        ir = self.template.image_rect
        scale = max(ir.width() / pix.width(), ir.height() / pix.height())
        self.card.image_scale = scale
        self.card.image_rotation = 0.0
        self.card.image_offset_x = 0.0
        self.card.image_offset_y = 0.0
        self._sync_rot_slider()

    def _clear_image(self):
        self.card.image_path = ""
        self.card.image_scale = 1.0
        self.card.image_rotation = 0.0
        self.card.image_offset_x = 0.0
        self.card.image_offset_y = 0.0
        self.img_path_label.setText("No image")
        self._sync_rot_slider()
        self._refresh_preview()
        self.card_changed.emit()

    def _rot_changed(self, v):
        self.card.image_rotation = float(v)
        self.rot_label.setText(f"{v}°")
        self._refresh_preview()
        self.card_changed.emit()

    def _sync_rot_slider(self):
        self.rot_slider.blockSignals(True)
        self.rot_slider.setValue(int(self.card.image_rotation))
        self.rot_label.setText(f"{int(self.card.image_rotation)}°")
        self.rot_slider.blockSignals(False)

    # -- Preview ------------------------------------------------------------

    def _refresh_preview(self):
        pix = render_card(self.card, self.template)
        scaled = pix.scaled(
            self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.preview.setPixmap(scaled)

    # -- Public interface ---------------------------------------------------

    def load_card(self, card: Card, template: CardTemplate, filepath=None):
        """Replace the current card with a new one, rebuilding controls if
        the template changed."""
        template_changed = (template.template_id != self.template.template_id)
        self.card = card
        self.template = template
        self.current_file = filepath
        self.preview.set_card(card, template)

        if template_changed:
            self._build_controls()

        self._populate_fields()
        img = card.image_path
        self.img_path_label.setText(os.path.basename(img) if img else "No image")
        self._sync_rot_slider()
        self._refresh_preview()

    def _populate_fields(self):
        """Push current card data into the text widgets."""
        for tf in self.template.text_fields:
            widget = self._field_widgets.get(tf.name)
            if widget is None:
                continue
            widget.blockSignals(True)
            text = self.card.fields.get(tf.name, "")
            if isinstance(widget, QTextEdit):
                widget.setPlainText(text)
            else:
                widget.setText(text)
            widget.blockSignals(False)

    def new_card(self):
        """Reset to a fresh blank card for the current template."""
        self.load_card(self.template.create_blank_card(), self.template)
        self.current_file = None

    def get_render(self) -> QPixmap:
        """Return a full-resolution rendered pixmap of the current card."""
        return render_card(self.card, self.template)


# ---------------------------------------------------------------------------
# Export dialog
# ---------------------------------------------------------------------------

class ExportDialog(QDialog):
    """Dialog that lets the user select saved cards and choose an export mode.

    Returns:
        1 = Export individual PDFs
        2 = Export A4 sheet
        0 = Cancelled
    """

    def __init__(self, card_entries: List[tuple], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Export Cards to PDF")
        self.setMinimumWidth(350)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Select cards to export:"))

        self.checkboxes = []
        scroll = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        for name, path in card_entries:
            cb = QCheckBox(name)
            cb.setChecked(True)
            cb.setProperty("filepath", str(path))
            self.checkboxes.append(cb)
            scroll_layout.addWidget(cb)
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)

        btn_row = QHBoxLayout()
        btn_single = QPushButton("Export Individual PDFs")
        btn_a4 = QPushButton("Export A4 Sheet")
        btn_cancel = QPushButton("Cancel")
        btn_row.addWidget(btn_single)
        btn_row.addWidget(btn_a4)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

        btn_single.clicked.connect(lambda: self.done(1))
        btn_a4.clicked.connect(lambda: self.done(2))
        btn_cancel.clicked.connect(self.reject)

    def selected_files(self) -> List[str]:
        return [cb.property("filepath") for cb in self.checkboxes if cb.isChecked()]
