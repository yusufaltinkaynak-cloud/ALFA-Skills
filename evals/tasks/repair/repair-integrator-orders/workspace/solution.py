from datetime import datetime

def adapt(rows):
    return [{'id':str(int(r['id'])),
             'amount_minor':round(float(r['total'])*100),
             'currency':r['currency'],
             'day':datetime.fromisoformat(r['placed_at']).date().isoformat()}
            for r in rows]
