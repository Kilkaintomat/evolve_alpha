"""Small, dependency-free experiment recorder and live dashboard."""

__version__ = "0.1.0"


def __getattr__(name):
    if name == "RunWriter":
        from .sdk import RunWriter
        return RunWriter
    raise AttributeError(name)
