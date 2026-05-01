"""Portrait card template — full-art card with only a title banner.

Template image: portrait.png (630x880 pixels).
Large image window fills most of the card below the title band.
"""

from pathlib import Path

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QFont, QColor

from dnd_cards.models import CardTemplate, TextField
from dnd_cards.templates import get_registry

_TEMPLATE_DIR = Path(__file__).resolve().parent
_DARK_INK = QColor(40, 30, 20)

portrait_template = CardTemplate(
    template_id="portrait",
    display_name="Portrait",
    template_image=_TEMPLATE_DIR / "portrait.png",
    width=630,
    height=880,
    image_rect=QRectF(26, 82, 578, 765),
    text_fields=[
        TextField(
            name="title",
            label="Title",
            rect=QRectF(40, 12, 550, 60),
            font=QFont("Serif", 26, QFont.Bold),
            color=_DARK_INK,
            alignment=Qt.AlignHCenter | Qt.AlignVCenter,
        ),
    ],
)

get_registry().register(portrait_template)
