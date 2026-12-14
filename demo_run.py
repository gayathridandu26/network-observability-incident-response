import json, os, tempfile, time, platform, socket
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from fastapi.testclient import TestClient
from service import app
from tcp_probe import probe

def main():
    with tempfile.TemporaryDirectory() as temp:
        with patch.dict(os.environ,{'LAB_DB':str(Path(temp)/'service.db'),'LAB_OPERATOR_TOKEN':'o'*32,'LAB_REVIEWER_TOKEN':'r'*32}), TestClient(app) as client:
            op={'Authorization':'Bearer '+'o'*32};rev={'Authorization':'Bearer '+'r'*32}
            def post(events):
                r=client.post('/events',headers=op,json={'events':events});r.raise_for_status();return r.json()
            def report():
                r=client.get('/incidents',headers=rev);r.raise_for_status();return r.json()
            fixture=json.loads(Path('fixtures/events.json').read_text());initial=post(fixture);replay=post(fixture);r=report()
            base=datetime(2026,1,2,tzinfo=timezone.utc);events=[]
            for i in range(500):
                for j,state in enumerate(('down','up')):events.append({'event_id':f'load-{i}-{j}','device':f'lab-{i}','signal':'bgp','state':state,'time':(base+timedelta(seconds=i+j)).isoformat()})
            start=time.perf_counter();batch=post(events);batch_ms=round((time.perf_counter()-start)*1000,2)
            with socket.socket() as s:
                s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.listen(2);up=probe('127.0.0.1',port,'loopback')
            down=probe('127.0.0.1',port,'loopback')
            with socket.socket() as s:
                s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('127.0.0.1',port));s.listen(2);recovery=probe('127.0.0.1',port,'loopback')
            post([up,down,recovery]);final=report();assert batch['inserted']==1000 and final['incidents']==504 and final['open']==1 and [up['state'],down['state'],recovery['state']]==['up','down','up']
            result={'scope':'Synthetic routing events plus live loopback TCP checks; no live BGP/OSPF routers','python':platform.python_version(),'initial_unique_events':initial['inserted'],'replay_duplicates':replay['duplicates'],'batch_inserted':batch['inserted'],'batch_api_ms':batch_ms,'total_unique_events':final['unique_events'],'incidents':final['incidents'],'open_incidents':final['open'],'loopback_states':[up['state'],down['state'],recovery['state']]}
            Path('demo/summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
