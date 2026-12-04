class Labels:
    def __init__(self): self.cache = {}
    def get(self, tenant, user, loader):
        key=(tenant,user)
        if key not in self.cache: self.cache[key]=list(loader(tenant,user))
        return list(self.cache[key])
