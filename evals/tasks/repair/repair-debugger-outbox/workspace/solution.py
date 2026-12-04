class Outbox:
    def __init__(self):
        self.pending = {}
        self.delivered = set()
    def publish(self, ident, payload):
        if ident not in self.delivered:
            self.pending[ident] = payload
    def flush(self, send, limit=None):
        count = 0
        for ident in list(self.pending):
            payload = self.pending.pop(ident)
            self.delivered.add(ident)
            send(ident, payload)
            count += 1
            if limit is not None and count >= limit:
                break
        return count
