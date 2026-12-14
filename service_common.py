import os, sqlite3, secrets, time, json, logging
from pathlib import Path
from contextlib import contextmanager
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import PlainTextResponse

log = logging.getLogger("network-lab")

def db_path():
    return Path(os.environ.get("LAB_DB", "output/service.db"))

@contextmanager
def db():
    path = db_path(); path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA busy_timeout=10000")
        conn.execute("PRAGMA journal_mode=WAL")
        with conn:
            yield conn
    finally:
        conn.close()

def role(authorization: str | None = Header(default=None)):
    tokens = {r: os.getenv(f"LAB_{r.upper()}_TOKEN", "") for r in ("operator", "reviewer")}
    if any(len(t)<24 for t in tokens.values()) or tokens["operator"] == tokens["reviewer"]:
        raise HTTPException(503, "Configure distinct tokens of at least 24 characters")
    supplied = (authorization or "").removeprefix("Bearer ")
    for r, token in tokens.items():
        if authorization and authorization.startswith("Bearer ") and secrets.compare_digest(supplied.encode(), token.encode()):
            return r
    raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate":"Bearer"})

def require(actual, expected):
    if actual != expected:
        raise HTTPException(403, "Role not permitted")

def audit_log(c, actor, action, object_id):
    c.execute("INSERT INTO audit_log(actor,action,object_id,at) VALUES (?,?,?,?)", (actor,action,str(object_id),time.time()))

def init_common(c):
    c.execute("CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, actor TEXT, action TEXT, object_id TEXT, at REAL)")

def make_app(title, init):
    app=FastAPI(title=title)
    @app.middleware("http")
    async def request_log(request: Request, call_next):
        start=time.monotonic(); response=await call_next(request)
        log.info(json.dumps({"method":request.method,"status":response.status_code,"duration_ms":round((time.monotonic()-start)*1000,2)}))
        return response
    @app.get("/health/live")
    def live(): return {"status":"ok"}
    @app.get("/health/ready")
    def ready():
        with db() as c: init(c); c.execute("SELECT 1")
        return {"status":"ready"}
    return app
