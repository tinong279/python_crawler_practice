import logging
from pathlib import Path

LOG_FILE_PATH=Path(__file__).resolve().parent/"app.log"

logger = logging.getLogger("sensor_monitor")
logger.setLevel(logging.INFO)

if not logger.handlers:
    formatter = logging.Formatter(
        "%(asctime)s|%(levelname)s|%(name)s|%(message)s"
    )

    file_handler = logging.FileHandler(LOG_FILE_PATH,encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)