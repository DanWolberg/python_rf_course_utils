# Eager imports for lightweight modules (PyQt6 only)
from .pyqt2python import h_gui
from .logging_widget import setup_logger


# Lazy imports for modules with heavy dependencies
def __getattr__(name):
    """
    Lazy import mechanism to avoid loading heavy dependencies unless needed.

    PlotWidget requires pyqtgraph and numpy, which are only imported
    when PlotWidget is actually accessed.
    """
    if name == 'PlotWidget':
        try:
            from .plot_widget import PlotWidget
            return PlotWidget
        except ImportError as e:
            raise ImportError(
                f"PlotWidget requires pyqtgraph and numpy. "
                f"Install with: pip install pyqtgraph numpy\n"
                f"Original error: {e}"
            ) from e
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ['h_gui', 'PlotWidget', 'setup_logger']
