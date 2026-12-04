class Labels:
    def __init__(self):
        self.cache = {}

    def get(self, tenant, user, loader):
        if not self.cache.get(user):
            self.cache[user] = loader(tenant, user)
        return self.cache[user]
