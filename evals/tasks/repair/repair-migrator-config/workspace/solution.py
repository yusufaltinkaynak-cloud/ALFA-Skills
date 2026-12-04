def upgrade(config):
    result=config.copy()
    http=result.setdefault('http',{})
    http['timeout_ms']=http.get('timeout_ms') or int(float(result.get('timeout_seconds',30))*1000)
    http['retries']=http.get('retries') or result.get('retries',3)
    result.pop('timeout_seconds',None)
    result.pop('retries',None)
    result['version']=2
    return result
