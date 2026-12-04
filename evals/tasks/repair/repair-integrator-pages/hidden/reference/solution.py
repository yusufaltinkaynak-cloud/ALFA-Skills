from copy import deepcopy

def collect(fetch):
    cursor=None; result=[]; seen=set(); cursors=set()
    while True:
        if cursor in cursors: raise ValueError('cursor cycle')
        cursors.add(cursor)
        page=fetch(cursor)
        for item in page['items']:
            key=(item['tenant'],item['id'])
            if key not in seen: result.append(deepcopy(item)); seen.add(key)
        cursor=page['next']
        if cursor is None: return result
