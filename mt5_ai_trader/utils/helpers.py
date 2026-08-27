"""Small shared utilities: logging setup, notifications, misc math."""
import os
import logging
import urllib.request
import urllib.parse

import config


def setup_logger(name: str = "mt5_ai_trader") -> logging.Logger:
    os.makedirs(config.LOG_DIR, exist_ok=True)
    logger = logging.getLogger(name)
    if logger.handlers:  # avoid duplicate handlers on repeated calls
        return logger
    logger.setLevel(logging.INFO)

    fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")

    file_handler = logging.FileHandler(config.APP_LOG_FILE)
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(fmt)
    logger.addHandler(console_handler)

    return logger


def send_telegram_message(text: str):
    """
    Optional trade-alert notification. Set TELEGRAM_BOT_TOKEN and
    TELEGRAM_CHAT_ID as environment variables to enable; silently no-ops
    otherwise.
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    try:
        urllib.request.urlopen(url, data=data, timeout=5)
    except Exception as e:
        logging.getLogger("mt5_ai_trader").warning("Telegram notify failed: %s", e)


def pip_size(symbol: str) -> float:
    """Rough pip size heuristic; JPY pairs use 0.01, everything else 0.0001.
    Gold (XAUUSD) commonly uses 0.01 as well."""
    if symbol.endswith("JPY"):
        return 0.01
    if symbol.startswith("XAU") or symbol.startswith("XAG"):
        return 0.01
    return 0.0001


def is_new_bar(last_seen_time, current_time) -> bool:
    return last_seen_time is None or current_time > last_seen_time
