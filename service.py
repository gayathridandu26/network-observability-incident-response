import json, time
from typing import Literal
from pydantic import BaseModel, Field, field_validator
from fastapi import Depends, HTTPException
from fastapi.responses import PlainTextResponse

class PrometheusResponse(PlainTextResponse):
    media_type = "text/plain; version=0.0.4"
from incident_engine import correlate,timestamp
from service_common import db,role,require,audit_log,init_common,make_app

class Event(BaseModel):
    event_id: str=Field(min_length=1,max_length=128)
    time: str=Field(min_length=1,max_length=64)
    device: str=Field(min_length=1,max_length=128,pattern=r'^[A-Za-z0-9_.-]+$')
    signal: Literal['bgp','ospf','interface','tcp']
    state: Literal['down','up']
    @field_validator('time')
    @classmethod
    def valid_time(cls,v):
        timestamp(v);return v

class Batch(BaseModel):
    events: list[Event]=Field(min_length=1,max_length=1000)

def init(c):
    init_common(c);c.execute("CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, payload TEXT)")

def report(c):
    return correlate([json.loads(r['payload']) for r in c.execute("SELECT payload FROM events")])

app=make_app("Network observability lab",init)

@app.post('/events',status_code=202)
def ingest(batch:Batch,actor=Depends(role)):
    require(actor,'operator');inserted=0;duplicates=0
    with db() as c:
        init(c);c.execute('BEGIN IMMEDIATE')
        count=c.execute('SELECT COUNT(*) FROM events').fetchone()[0]
        for e in batch.events:
            payload=json.dumps(e.model_dump(),sort_keys=True);row=c.execute('SELECT payload FROM events WHERE id=?',(e.event_id,)).fetchone()
            if row:
                if row['payload']!=payload: raise HTTPException(409,'Conflicting event ID; batch rolled back')
                duplicates+=1;continue
            if count+inserted>=20000: raise HTTPException(409,'Lab event capacity reached; archive offline')
            c.execute('INSERT INTO events VALUES (?,?)',(e.event_id,payload));inserted+=1
        audit_log(c,actor,'ingest',f'{inserted} inserted, {duplicates} duplicate')
    return {'inserted':inserted,'duplicates':duplicates}

@app.get('/incidents')
def incidents(actor=Depends(role)):
    with db() as c:
        init(c);return report(c)

@app.get('/audit-log')
def logs(actor=Depends(role)):
    require(actor,'reviewer')
    with db() as c:
        init(c);return [dict(r) for r in c.execute('SELECT * FROM audit_log ORDER BY id DESC LIMIT 100')]

@app.get('/metrics',response_class=PrometheusResponse)
def metrics():
    with db() as c:
        init(c);r=report(c)
    vals={'lab_network_events_total':r['unique_events'],'lab_network_incidents':r['incidents'],'lab_network_open_incidents':r['open']}
    return ''.join(f'{k} {v}\n' for k,v in vals.items())
