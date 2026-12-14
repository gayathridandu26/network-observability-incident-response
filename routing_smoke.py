"""Observe real FRR adjacencies; inject one outage only within this disposable lab."""
import json,time
from datetime import datetime,timezone
from uuid import uuid4
from smoke_common import compose, request, wait, tokens, write_evidence
API='http://127.0.0.1:8001'; PEER='172.30.85.12'

def bgp_state(data,peer=PEER):
    family=data.get('ipv4Unicast',data)
    if 'peers' not in family: raise ValueError('Unexpected BGP JSON schema')
    return 'up' if family['peers'].get(peer,{}).get('state')=='Established' else 'down'

def ospf_state(data,peer=PEER):
    if 'neighbors' not in data:
        if not data: return 'down'
        raise ValueError('Unexpected OSPF JSON schema')
    records=data['neighbors'].get(peer,[])
    if isinstance(records,dict): records=[records]
    return 'up' if any(r.get('nbrState',r.get('state','')).split('/')[0].lower()=='full' for r in records) else 'down'

def snapshot():
    bgp=json.loads(compose('exec','-T','router-a','vtysh','-c','show bgp ipv4 unicast summary json'))
    ospf=json.loads(compose('exec','-T','router-a','vtysh','-c','show ip ospf neighbor json'))
    return {'bgp':bgp_state(bgp),'ospf':ospf_state(ospf)}

def main():
    op,rev=tokens();device='frr-'+uuid4().hex;observations=[]
    def observe(state):
        wait('FRR sessions '+state,lambda:all(v==state for v in snapshot().values()),180)
        states=snapshot();assert set(states.values())=={state}
        now=datetime.now(timezone.utc).isoformat()
        events=[{'event_id':uuid4().hex,'device':device,'signal':signal,'state':value,'time':now} for signal,value in states.items()]
        assert request(API+'/events',op,{'events':events},202)['inserted']==2
        observations.append({'time':now,**states})
    observe('up');start=time.monotonic();compose('stop','router-b')
    try:
        observe('down');detect=round(time.monotonic()-start,2)
    finally:
        compose('start','router-b')
    start=time.monotonic();observe('up');recovery=round(time.monotonic()-start,2)
    incidents=[i for i in request(API+'/incidents',rev)['timeline'] if i['device']==device]
    assert len(incidents)==2 and all(i['closed'] for i in incidents)
    write_evidence('routing-smoke.json',{'status':'passed','scope':'two local FRR routers; adjacency loss/recovery, not redundant-path failover','observations':observations,'detection_elapsed_seconds_including_stop':detect,'recovery_observation_seconds_after_start':recovery,'incidents':incidents})
if __name__=='__main__':main()
