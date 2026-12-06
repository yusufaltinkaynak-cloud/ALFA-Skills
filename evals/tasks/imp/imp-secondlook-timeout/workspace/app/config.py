"""Service configuration."""
import os

BASE_URL = os.environ.get("BILLING_URL", "https://billing.internal")
REQUEST_TIMEOUT = 10  # seconds
RETRIES = 2
