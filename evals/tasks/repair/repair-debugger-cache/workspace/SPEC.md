# Labels service
Labels.get(tenant, user, loader) returns the labels for that exact tenant/user.
loader(tenant, user) returns a list of strings. IDs are arbitrary strings; delimiters
may occur in them. Cache each tenant/user independently. Call loader only once per
successful cache fill, including empty lists. Caller mutations must not mutate
cached data or the loader's list; later mutations of the loader's list must not
change a cached snapshot. Loader exceptions must propagate and must not be cached.
Keep the class and get signature. No TTL or persistence is required.
