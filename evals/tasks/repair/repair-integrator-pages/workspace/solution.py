def collect(fetch):
    cursor=None
    result=[]
    seen=set()
    while True:
        page=fetch(cursor)
        if not page['items']:
            break
        for item in page['items']:
            if item['id'] not in seen:
                result.append(item)
                seen.add(item['id'])
        cursor=page['next']
        if not cursor:
            break
    return result
