"""Actual loopback HTTP with a separate Uvicorn process, no Docker required."""
import os, socket, subprocess, sys
from smoke_common import request, wait

def test_real_http_and_metrics(tmp_path):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    env=dict(os.environ,LAB_DB=str(tmp_path/'state.db'),LAB_OPERATOR_TOKEN='o'*32,LAB_REVIEWER_TOKEN='r'*32)
    proc=subprocess.Popen([sys.executable,'-m','uvicorn','service:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    base=f'http://127.0.0.1:{port}'
    try:
        wait('local HTTP service',lambda:request(base+'/health/ready')['status']=='ready',20)
        request(base+'/audit-log',expected=401)
        request(base+'/audit-log','o'*32,expected=403)
        assert request(base+'/audit-log','r'*32)==[]
        from urllib.request import urlopen
        with urlopen(base+'/metrics',timeout=5) as r:
            assert r.headers.get_param('version')=='0.0.4'
            assert r.read().decode().startswith('lab_')
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
