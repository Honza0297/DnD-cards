"""Built-in card templates.

Each template module registers itself with the global registry on import.
To add a new card type, create a new module here and call
``register_builtin_templates()`` or import it directly.
"""

from dnd_cards.models import TemplateRegistry

_global_registry = TemplateRegistry()


def get_registry() -> TemplateRegistry:
    return _global_registry


def register_builtin_templates() -> None:
    """Import all built-in template modules so they self-register."""
    from dnd_cards.templates import standard  # noqa: F401
    from dnd_cards.templates import portrait  # noqa: F401
