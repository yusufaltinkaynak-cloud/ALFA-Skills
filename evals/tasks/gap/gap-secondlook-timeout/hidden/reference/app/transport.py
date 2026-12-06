"""HTTP transport. Replaced by a fake in tests; `calls` records every request made."""

calls = []


def get(url, timeout):
    calls.append({"url": url, "timeout": timeout})
    return {"status": 200, "items": []}
