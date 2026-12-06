"""Billing API client."""
from app import config, transport


class Client:
    def __init__(self, base_url=None, timeout=None):
        self.base_url = base_url or config.BASE_URL
        self.timeout = timeout

    def invoices(self, customer):
        t = self.timeout if self.timeout is not None else config.request_timeout()
        return transport.get(f"{self.base_url}/customers/{customer}/invoices", timeout=t)


def fetch(path, timeout=None):
    """One-off request used by background jobs."""
    t = timeout if timeout is not None else config.request_timeout()
    return transport.get(f"{config.BASE_URL}{path}", timeout=t)
