import argparse, json
from pathlib import Path
from datetime import datetime, timezone

def timestamp(value):
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    if t.tzinfo is None: raise ValueError('timezone required')
    return t.astimezone(timezone.utc)

def correlate(events):
    unique={}
    for e in events:
        key=e['event_id']
        if key in unique and unique[key]!=e: raise ValueError('conflicting duplicate event')
        unique[key]=e
    ordered=sorted(unique.values(),key=lambda e:(timestamp(e['time']),e['event_id']))
    active={}; incidents=[]
    for e in ordered:
        k=(e['device'],e['signal']); state=e['state']; t=timestamp(e['time'])
        if state not in ('down','up'): raise ValueError('invalid state')
        if state=='down':
            if k not in active:
                active[k]={'device':k[0],'signal':k[1],'opened':e['time'],'closed':None,'duration_seconds':None,'event_ids':[]}
                incidents.append(active[k])
            active[k]['event_ids'].append(e['event_id'])
        elif k in active:
            incident=active.pop(k);incident['closed']=e['time'];incident['event_ids'].append(e['event_id'])
            incident['duration_seconds']=(t-timestamp(incident['opened'])).total_seconds()
    closed=[x['duration_seconds'] for x in incidents if x['closed'] is not None]
    return {'input_events':len(events),'unique_events':len(unique),'incidents':len(incidents),'open':len(active),'mean_observed_outage_seconds':sum(closed)/len(closed) if closed else None,'timeline':incidents}

def main():
    p=argparse.ArgumentParser(description='Correlate synthetic network state events');p.add_argument('--events',type=Path,default=Path('fixtures/events.json'));p.add_argument('--output',type=Path,default=Path('output/incidents.json'));a=p.parse_args()
    report=correlate(json.loads(a.events.read_text(encoding='utf-8')));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='timeline'},indent=2))
if __name__=='__main__':main()
