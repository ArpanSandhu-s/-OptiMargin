"""Read local .env or process variables without exposing password."""
import os
from .model import ROOT

def connect():
    import psycopg
    config = {}
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip() or line.lstrip().startswith("#"): continue
            k, sep, v = line.partition("=")
            if not sep: raise ValueError("Malformed .env line; use KEY=value")
            config[k.strip()] = v.strip()
    # A DSN is supported for disposable integration-test servers.
    if os.environ.get("OPTIMARGIN_DSN"):
        return psycopg.connect(os.environ["OPTIMARGIN_DSN"], connect_timeout=5)
    def val(k, default=None): return os.environ.get(k,config.get(k,default))
    if not val("DB_PASSWORD") or val("DB_PASSWORD")=="replace_with_your_local_password":
        raise ValueError("Set DB_PASSWORD in .env; copy .env.example first.")
    return psycopg.connect(host=val("DB_HOST","localhost"),port=int(val("DB_PORT","5432")),
        dbname=val("DB_NAME","optimargin"),user=val("DB_USER","optimargin_app"),
        password=val("DB_PASSWORD"),connect_timeout=5)
