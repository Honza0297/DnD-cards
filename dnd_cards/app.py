"""Application entry point.

Sets up the template registry, card store, and launches the main window.
"""

import sys
import os
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication

from dnd_cards.templates import register_builtin_templates, get_registry
from dnd_cards.storage import CardStore
from dnd_cards.main_window import MainWindow

SAVES_DIR = Path(__file__).resolve().parent.parent / "saves"


def main():
    register_builtin_templates()

    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    registry = get_registry()
    store = CardStore(SAVES_DIR)

    window = MainWindow(registry, store)
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
