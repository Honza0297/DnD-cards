"""Data models for cards and card templates.

A Card holds the user's content (text, image, transforms).
A CardTemplate defines a card type's visual layout (regions, fonts, colors)
and knows how to produce a blank Card for itself.

To add a new card type, create a CardTemplate instance and register it
with the TemplateRegistry.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QFont, QColor


# ---------------------------------------------------------------------------
# Text field specification
# ---------------------------------------------------------------------------

@dataclass
class TextField:
    """Defines one text region on a card template.

    Attributes:
        name:       Machine key used in Card.fields (e.g. "title").
        label:      Human-readable label shown in the editor UI.
        rect:       Bounding box in card-pixel coordinates.
        font:       Base font (may be shrunk at render time).
        color:      Text color.
        alignment:  Qt alignment flags for rendering.
        multiline:  If True the field word-wraps and uses a QTextEdit;
                    otherwise it is a single-line QLineEdit.
    """
    name: str
    label: str
    rect: QRectF
    font: QFont
    color: QColor
    alignment: int = Qt.AlignLeft | Qt.AlignVCenter
    multiline: bool = False


# ---------------------------------------------------------------------------
# Card template
# ---------------------------------------------------------------------------

@dataclass
class CardTemplate:
    """Blueprint for a card type.

    Holds everything that is constant across all cards of the same type:
    the background image path, pixel dimensions, field layout, and
    the region where user artwork is clipped.
    """
    template_id: str
    display_name: str
    template_image: Path
    width: int
    height: int
    image_rect: QRectF
    text_fields: List[TextField]

    def create_blank_card(self) -> Card:
        """Return a new Card with empty fields for this template."""
        fields = {tf.name: "" for tf in self.text_fields}
        return Card(template_id=self.template_id, fields=fields)


# ---------------------------------------------------------------------------
# Card (user data)
# ---------------------------------------------------------------------------

@dataclass
class Card:
    """Mutable user data for a single card.

    Serialised to / from JSON for persistence.  The template_id ties
    the card back to its CardTemplate so the renderer knows the layout.
    """
    template_id: str
    fields: Dict[str, str] = field(default_factory=dict)
    image_path: str = ""
    image_scale: float = 1.0
    image_rotation: float = 0.0
    image_offset_x: float = 0.0
    image_offset_y: float = 0.0

    # -- Serialisation ------------------------------------------------------

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Card:
        # Migrate legacy saves that stored text fields at the top level
        if "fields" in data:
            fields = data["fields"]
        else:
            fields = {}
            for key in ("title", "type", "price", "description"):
                if key in data:
                    fields[key] = data[key]

        return cls(
            template_id=data.get("template_id", "standard"),
            fields=fields,
            image_path=data.get("image_path", ""),
            image_scale=data.get("image_scale", 1.0),
            image_rotation=data.get("image_rotation", 0.0),
            image_offset_x=data.get("image_offset_x", 0.0),
            image_offset_y=data.get("image_offset_y", 0.0),
        )

    def save(self, path: Path) -> None:
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path: Path) -> Card:
        with open(path) as f:
            return cls.from_dict(json.load(f))


# ---------------------------------------------------------------------------
# Template registry
# ---------------------------------------------------------------------------

class TemplateRegistry:
    """Central lookup for all available card templates.

    Usage:
        registry = TemplateRegistry()
        registry.register(my_template)
        tpl = registry.get("standard")
    """

    def __init__(self) -> None:
        self._templates: Dict[str, CardTemplate] = {}

    def register(self, template: CardTemplate) -> None:
        self._templates[template.template_id] = template

    def get(self, template_id: str) -> CardTemplate:
        return self._templates[template_id]

    def list_ids(self) -> List[str]:
        return list(self._templates.keys())

    def list_templates(self) -> List[CardTemplate]:
        return list(self._templates.values())
