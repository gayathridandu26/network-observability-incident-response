import json, unittest
from pathlib import Path
from incident_engine import correlate
class IncidentTests(unittest.TestCase):
    def test_replay(self):
        r=correlate(json.loads(Path('fixtures/events.json').read_text()));self.assertEqual(r['input_events'],8);self.assertEqual(r['unique_events'],6);self.assertEqual(r['incidents'],3);self.assertEqual(r['open'],1);self.assertEqual(r['mean_observed_outage_seconds'],120)
    def test_empty(self): self.assertIsNone(correlate([])['mean_observed_outage_seconds'])
    def test_conflict(self):
        events=json.loads(Path('fixtures/events.json').read_text());events[-1]=dict(events[-1],state='up')
        with self.assertRaises(ValueError):correlate(events)
    def test_repeated_incident(self):
        e=lambda i,s:{'event_id':str(i),'time':f'2026-01-01T00:0{i}:00Z','device':'a','signal':'bgp','state':s}
        r=correlate([e(1,'down'),e(2,'up'),e(3,'down')]);self.assertEqual(r['incidents'],2);self.assertEqual(r['open'],1)
