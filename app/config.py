import os


def database_path() -> str:
    """Return the SQLite database file path from environment or default."""
    return os.getenv("SPLITBILL_DB") or os.getenv("DB_PATH") or "splitbill.db"


def currency_label() -> str:
    """Return the currency label used in formatted summaries."""
    return os.getenv("SPLITBILL_CURRENCY") or os.getenv("CURRENCY") or "Rs"
