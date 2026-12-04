from copy import deepcopy
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def upgrade(config):
    result=deepcopy(config); version=result.get('version',1)
    if version not in (1,2): raise ValueError('version')
    if version==2: return result
    http=result.setdefault('http',{})
    if not isinstance(http,dict): raise ValueError('http')
    if 'timeout_ms' not in http:
        value=result.get('timeout_seconds',30)
        if isinstance(value,bool): raise ValueError('boolean timeout')
        try:
            n=Decimal(str(value))
            if not n.is_finite() or n<0: raise ValueError('timeout')
            http['timeout_ms']=int((n*1000).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
        except InvalidOperation as e: raise ValueError('timeout') from e
    if 'retries' not in http: http['retries']=result.get('retries',3)
    result.pop('timeout_seconds',None); result.pop('retries',None); result['version']=2
    return result
