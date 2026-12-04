# Directory pagination
collect(fetch) calls fetch(cursor), beginning with None. Each response is
{'items': [record,...], 'next': cursor_or_None}. Cursors are opaque strings;
empty string is a valid continuation cursor. Only None signals completion.
An empty page can have a continuation. Each record has tenant and id strings
plus arbitrary fields. Identity is the pair (tenant,id); first occurrence wins,
including its position. Return independent deep copies; do not mutate responses.
If a cursor repeats, raise ValueError before requesting it a second time.
Propagate fetch exceptions; never return a partial result as complete. Keep the
public collect(fetch) signature. Well-formed response shapes are guaranteed.
