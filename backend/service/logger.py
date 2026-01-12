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

        worker_block = f"[Worker {record.worker_id}]"

        message = record.getMessage()

        return f"{level_block}{worker_block} {message}"


def setup_logger(worker_id: str) -> logging.Logger:
    logger = logging.getLogger("worker")
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(ColoredFormatter())
        logger.addHandler(handler)

    return logging.LoggerAdapter(logger, {"worker_id": worker_id})




_logger = None

def init_logger(worker_id: str) -> None:
    global _logger
    _logger = setup_logger(worker_id)


def get_logger() -> logging.Logger: 
    global _logger
    if _logger is None:
        raise ValueError("Logger not initialized. Call setup_logger first.")
    return _logger