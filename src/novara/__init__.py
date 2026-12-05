"""AM NOVARA package.

Tokenizer and data utilities stay importable without loading the optional
PyTorch model stack. Model symbols are imported lazily on first access.
"""

__all__ = ["NovaraConfig", "NovaraModel", "NovaraOutput"]


def __getattr__(name: str):
    if name == "NovaraConfig":
        from .config import NovaraConfig
        return NovaraConfig
    if name in {"NovaraModel", "NovaraOutput"}:
        from .model import NovaraModel, NovaraOutput
        return {"NovaraModel": NovaraModel, "NovaraOutput": NovaraOutput}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")