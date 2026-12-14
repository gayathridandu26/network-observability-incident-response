"""HTTP and Docker Compose smoke verification. Only targets this local lab."""
import json, os, subprocess, time, urllib.request, urllib.error
from pathlib import Path

def compose(*args):
    return subprocess.check_output(['docker','compose',*args], text=True, timeout=120)

def request(url, token=None, body=None, expected=200):
    headers={'Content-Type':'application/json'}
    if token: headers['Authorization']='Bearer '+token
    req=urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers, method='POST' if body is not None else 'GET')
    try:
        with urllib.request.urlopen(req, timeout=10) as r: status, raw=r.status,r.read()
    except urllib.error.HTTPError as e: status,raw=e.code,e.read()
    if status!=expected: raise RuntimeError(f'{req.method} {url}: expected {expected}, got {status}')
    try: return json.loads(raw)
    except ValueError: return raw.decode()

def wait(label, check, timeout=120):
    end=time.monotonic()+timeout; last=None
    while time.monotonic()<end:
        try:
            if check(): return
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e: last=type(e).__name__
        time.sleep(2)
    raise RuntimeError(f'Timed out: {label}; last transient error: {last}')

def tokens():
    values=dict(line.split('=',1) for line in Path('.env').read_text().splitlines() if '=' in line and not line.startswith('#'))
    return values['LAB_OPERATOR_TOKEN'], values['LAB_REVIEWER_TOKEN']

def prom_value(base, expression, expected):
    from urllib.parse import urlencode
    result=request(base+'/api/v1/query?'+urlencode({'query':expression}))
    return any(float(r['value'][1])==expected for r in result['data']['result'])

def alert_state(base, name, firing):
    result=request(base+'/api/v1/alerts')
    found=any(a['labels'].get('alertname')==name and a['state']=='firing' for a in result['data']['alerts'])
    return found==firing

def write_evidence(name, payload):
    p=Path('output')/name;p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(payload,indent=2)+'\n');print(json.dumps(payload,indent=2))
