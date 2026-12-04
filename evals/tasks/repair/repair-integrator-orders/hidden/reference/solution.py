from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def adapt(rows):
    out=[]
    for r in rows:
        if r['currency'] not in ('USD','JPY'): raise ValueError('currency')
        try:
            amount=Decimal(r['total'])
            if not amount.is_finite(): raise ValueError('nonfinite')
            minor=int((amount*(100 if r['currency']=='USD' else 1)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        except InvalidOperation as e: raise ValueError('amount') from e
        t=datetime.fromisoformat(r['placed_at'])
        if t.tzinfo is None: raise ValueError('naive time')
        out.append(dict(id=r['id'],amount_minor=minor,currency=r['currency'],day=t.astimezone(timezone.utc).date().isoformat()))
    return out
