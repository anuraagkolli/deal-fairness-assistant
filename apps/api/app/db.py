# apps/api/app/db.py
from sqlalchemy import create_engine, text
from .config import get_settings

def make_engine():
    s = get_settings()
    url = f"postgresql://{s.db_user}:{s.db_pass}@{s.db_host}:{s.db_port}/{s.db_name}"
    return create_engine(url, pool_pre_ping=True)
