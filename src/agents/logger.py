import os
import logging
from datetime import datetime, timezone
from pythonjsonlogger.json import JsonFormatter

LOG_FILE_PATH = os.path.join(os.getcwd(), "logs", "agent_activity.log")

_current_handler_path = None

def get_agent_activity_logger() -> logging.Logger:
    """
    Returns a configured standard logging.Logger instance with a FileHandler and JsonFormatter.
    Prevents potential file lock contention across worker processes while ensuring structured NDJSON.
    """
    global _current_handler_path
    logger = logging.getLogger("agent_activity_logger")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Ensure handler targets the currently configured LOG_FILE_PATH
    if _current_handler_path != LOG_FILE_PATH or not logger.handlers:
        for handler in list(logger.handlers):
            handler.close()
            logger.removeHandler(handler)

        log_dir = os.path.dirname(os.path.abspath(LOG_FILE_PATH))
        os.makedirs(log_dir, exist_ok=True)

        file_handler = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
        formatter = JsonFormatter("%(timestamp)s %(task_id)s %(agent_name)s %(action_details)s")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        _current_handler_path = LOG_FILE_PATH

    return logger

def log_agent_activity(task_id: str, agent_name: str, action_details: str) -> None:
    """
    Appends a structured JSON object to logs/agent_activity.log via Python's standard logging module.
    Each line is an independent JSON object formatted as:
    {"timestamp": "...", "task_id": "...", "agent_name": "...", "action_details": "..."}
    """
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    logger = get_agent_activity_logger()
    logger.info(
        "",
        extra={
            "timestamp": now_str,
            "task_id": str(task_id),
            "agent_name": agent_name,
            "action_details": action_details,
        }
    )
