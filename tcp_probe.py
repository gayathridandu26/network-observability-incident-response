"""Single authorized TCP endpoint probe; run on an isolated local lab only."""
import socket, uuid, time
from datetime import datetime,timezone

def probe(host,port,device,timeout=1):
    if not 0<timeout<=5: raise ValueError('timeout must be within 0–5 seconds')
    try:
        with socket.create_connection((host,port),timeout=timeout): state='up'
    except OSError: state='down'
    return {'event_id':str(uuid.uuid4()),'time':datetime.now(timezone.utc).isoformat(),'device':device,'signal':'tcp','state':state}
