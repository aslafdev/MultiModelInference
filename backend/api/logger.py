import logging


LEVEL_COLORS = {
    "DEBUG": "\033[34m",    # blue
    "INFO": "\033[32m",     # green
    "WARNING": "\033[33m",  # yellow
    "ERROR": "\033[31m",    # red
    "CRITICAL": "\033[35m", # magenta
}

RESET = "\033[0m"


class ColoredFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        level = record.levelname
        color = LEVEL_COLORS.get(level, "")

        level_block = f"{color}[{level}]{RESET}"
        message = record.getMessage()

        return f"{level_block} {message}"


def setup_logger() -> logging.Logger:
    logger = logging.getLogger("worker")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(ColoredFormatter())
        logger.addHandler(handler)

    return logger


logger = setup_logger()




