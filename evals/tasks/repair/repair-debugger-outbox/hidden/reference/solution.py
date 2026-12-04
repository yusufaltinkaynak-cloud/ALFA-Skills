class Outbox:
    def __init__(self): self.pending={}; self.delivered=set()
    def publish(self, ident, payload):
        if ident not in self.delivered and ident not in self.pending:
            self.pending[ident]=payload
    def flush(self, send, limit=None):
        if limit is not None and limit < 0: raise ValueError('negative limit')
        count=0
        for ident in list(self.pending):
            if limit is not None and count >= limit: break
            send(ident,self.pending[ident])
            del self.pending[ident]; self.delivered.add(ident); count+=1
        return count
