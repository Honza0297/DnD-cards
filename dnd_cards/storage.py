"""Card persistence layer.

All saved cards live as individual JSON files inside a configurable
directory.  This module provides a clean interface so the rest of the
app never touches the filesystem directly for card I/O.
"""

from pathlib import Path
from typing import List, Tuple

from dnd_cards.models import Card


class CardStore:
    """Manages a directory of saved card JSON files.

    Attributes:
        directory: The folder where card files are stored.
    """

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def list_cards(self) -> List[Tuple[str, Path]]:
        """Return (display_name, path) pairs sorted alphabetically."""
        return sorted(
            [(f.stem, f) for f in self.directory.glob("*.json")],
            key=lambda t: t[0].lower(),
        )

    def load(self, path: Path) -> Card:
        return Card.load(path)

    def save(self, card: Card, path: Path) -> None:
        card.save(path)

    def delete(self, path: Path) -> None:
        path.unlink(missing_ok=True)

    def suggest_path(self, card: Card) -> Path:
        """Generate a default save path from the card's title field."""
        name = card.fields.get("title", "").strip() or "untitled"
        safe = "".join(c if c.isalnum() or c in " _-" else "_" for c in name)
        return self.directory / f"{safe}.json"
