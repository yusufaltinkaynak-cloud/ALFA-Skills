"""Service configuration."""
import os

BASE_URL = os.environ.get("BILLING_URL", "https://billing.internal")
DEFAULT_TIMEOUT = 10  # seconds
RETRIES = 2


def request_timeout():
    """BILLING_TIMEOUT in seconds, read when a request is made; 10 when unset."""
    raw = os.environ.get("BILLING_TIMEOUT", "").strip()
    return float(raw) if raw else DEFAULT_TIMEOUT
