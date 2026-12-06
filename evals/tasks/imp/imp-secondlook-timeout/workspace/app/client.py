"""Billing API client."""
from app import config, transport


class Client:
    def __init__(self, base_url=None, timeout=config.REQUEST_TIMEOUT):
        self.base_url = base_url or config.BASE_URL
        self.timeout = timeout

    def invoices(self, customer):
        return transport.get(f"{self.base_url}/customers/{customer}/invoices", timeout=self.timeout)


def fetch(path, timeout=10):
    """One-off request used by background jobs."""
    return transport.get(f"{config.BASE_URL}{path}", timeout=timeout)
