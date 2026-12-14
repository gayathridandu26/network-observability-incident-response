"""Requires a fresh disposable Compose stack with monitoring enabled."""
from datetime import datetime,timezone,timedelta
from uuid import uuid4
from smoke_common import compose, request, wait, tokens, prom_value, alert_state, write_evidence
API='http://127.0.0.1:8001'; PROM='http://127.0.0.1:9091'

def main():
    op,rev=tokens();wait('API ready',lambda:request(API+'/health/ready')['status']=='ready')
    request(API+'/incidents',expected=401);request(API+'/audit-log',op,expected=403)
    base=datetime.now(timezone.utc);device='smoke-'+uuid4().hex
    def event(state,i):return {'event_id':uuid4().hex,'device':device,'signal':'tcp','state':state,'time':(base+timedelta(seconds=i)).isoformat()}
    down=event('down',0);up=event('up',1)
    assert request(API+'/events',op,{'events':[down]},202)['inserted']==1
    assert request(API+'/events',op,{'events':[down]},202)['duplicates']==1
    wait('Prometheus target up',lambda:prom_value(PROM,'up{job="network-lab"}',1));wait('open incident metric',lambda:prom_value(PROM,'lab_network_open_incidents',1));wait('alert firing',lambda:alert_state(PROM,'LabFindingPresent',True))
    compose('restart','api');wait('API restarted',lambda:request(API+'/health/ready')['status']=='ready');assert request(API+'/incidents',rev)['open']==1
    request(API+'/events',op,{'events':[up]},202);assert request(API+'/incidents',rev)['open']==0
    wait('incident metric cleared',lambda:prom_value(PROM,'lab_network_open_incidents',0));wait('alert resolved',lambda:alert_state(PROM,'LabFindingPresent',False))
    write_evidence('deployment-smoke.json',{'status':'passed','scope':'fresh Docker Compose synthetic event lab','persisted_after_restart':True,'duplicate_ignored':True,'prometheus_scrape':True,'alert_fired_and_resolved':True})
if __name__=='__main__':main()
