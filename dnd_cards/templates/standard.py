"""Standard card template — the classic D&D-style card with title,
image, type/price strip, and description area.

Template image: template.png (630x880 pixels).
"""

from pathlib import Path

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QFont, QColor

from dnd_cards.models import CardTemplate, TextField
from dnd_cards.templates import get_registry

_TEMPLATE_DIR = Path(__file__).resolve().parent
_DARK_INK = QColor(40, 30, 20)

standard_template = CardTemplate(
    template_id="standard",
    display_name="Standard",
    template_image=_TEMPLATE_DIR / "standard.png",
    width=630,
    height=880,
    image_rect=QRectF(22, 96, 585, 341),
    text_fields=[
        TextField(
            name="title",
            label="Title",
            rect=QRectF(40, 22, 550, 55),
            font=QFont("Serif", 24, QFont.Bold),
            color=_DARK_INK,
            alignment=Qt.AlignHCenter | Qt.AlignVCenter,
        ),
        TextField(
            name="type",
            label="Type",
            rect=QRectF(40, 452, 270, 45),
            font=QFont("Serif", 18, QFont.Bold),
            color=_DARK_INK,
            alignment=Qt.AlignLeft | Qt.AlignVCenter,
        ),
        TextField(
            name="price",
            label="Price",
            rect=QRectF(350, 452, 240, 45),
            font=QFont("Serif", 18, QFont.Bold),
            color=_DARK_INK,
            alignment=Qt.AlignRight | Qt.AlignVCenter,
        ),
        TextField(
            name="description",
            label="Description",
            rect=QRectF(60, 535, 540, 310),
            font=QFont("Serif", 18),
            color=_DARK_INK,
            alignment=Qt.AlignLeft | Qt.AlignTop,
            multiline=True,
        ),
    ],
)

get_registry().register(standard_template)
