import logging
import sys
from PyQt6.QtWidgets import QTextBrowser

class LoggingWidget(logging.Handler):
    def __init__(self, text_browser):
        super().__init__()
        self.text_browser = text_browser
        # Use same formatter as console handler
        self.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    def emit(self, record):
        msg = self.format(record)
        self.text_browser.append(msg)

# Dual logger setup (console and QTextBrowser)
def setup_logger(text_browser=None, name='pyqt_app' , level=logging.DEBUG, file_name=None, is_console=True) -> logging.Logger:
    """
    Setup a logger with a QTextBrowser handler

    Args:
        text_browser: PyQt QTextBrowser widget (optional)
        name: Logger name, used to identify the logger
        level: Logger level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        file_name: Log file name (optional)
        is_console: Dump log messages to console if True

    Returns:
        logging.Logger: Configured logger instance with handlers attached
    """
    # Root logger
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Clear existing handlers to prevent duplicates
    logger.handlers.clear()

    if file_name is not None:
        file_handler = logging.FileHandler(file_name)
        file_handler.setLevel(level)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(file_handler)

    # Console Handler (keeps console output)
    if is_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(console_handler)

    # QTextBrowser Handler (if provided)
    if text_browser:
        text_browser_handler = LoggingWidget(text_browser)
        text_browser_handler.setLevel(level)
        logger.addHandler(text_browser_handler)

    return logger
