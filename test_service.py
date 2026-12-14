import os,tempfile,unittest,json,socket
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from service import app
from tcp_probe import probe

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{'LAB_DB':str(Path(self.temp.name)/'state.db'),'LAB_OPERATOR_TOKEN':'o'*32,'LAB_REVIEWER_TOKEN':'r'*32});self.env.start();self.addCleanup(self.env.stop)
        self.client=TestClient(app);self.addCleanup(self.client.close);self.op={'Authorization':'Bearer '+'o'*32};self.rev={'Authorization':'Bearer '+'r'*32}
    def post(self,events): return self.client.post('/events',headers=self.op,json={'events':events})
    def test_replay_and_persistence(self):
        events=json.loads(Path('fixtures/events.json').read_text());self.assertEqual(self.post(events).json(),{'inserted':6,'duplicates':2});self.assertEqual(self.post(events).json()['duplicates'],8)
        with TestClient(app) as other: r=other.get('/incidents',headers=self.rev).json();self.assertEqual(r['incidents'],3);self.assertEqual(r['open'],1)
        self.assertIn('lab_network_events_total 6',self.client.get('/metrics').text)
    def test_atomic_conflict(self):
        e=json.loads(Path('fixtures/events.json').read_text())[0];self.post([e]);r=self.post([dict(e,event_id='new'),dict(e,state='down')]);self.assertEqual(r.status_code,409);self.assertEqual(self.client.get('/incidents',headers=self.rev).json()['unique_events'],1)
    def test_auth_and_validation(self):
        self.assertEqual(self.client.get('/incidents').status_code,401);self.assertEqual(self.post([{'event_id':'invalid'}]).status_code,422)
        e=json.loads(Path('fixtures/events.json').read_text())[0];self.assertEqual(self.client.post('/events',headers=self.rev,json={'events':[e]}).status_code,403)
        self.assertEqual(self.post([dict(e,time='2026-01-01T00:00:00')]).status_code,422)
    def test_live_loopback_failure_recovery(self):
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.listen(2);up=probe('127.0.0.1',port,'lab-service')
        down=probe('127.0.0.1',port,'lab-service')
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('127.0.0.1',port));s.listen(2);recovered=probe('127.0.0.1',port,'lab-service')
        self.assertEqual([up['state'],down['state'],recovered['state']],['up','down','up']);self.assertEqual(self.post([up,down,recovered]).status_code,202)
        r=self.client.get('/incidents',headers=self.rev).json();self.assertEqual(r['incidents'],1);self.assertEqual(r['open'],0)
    def test_health(self): self.assertEqual(self.client.get('/health/ready').status_code,200)
