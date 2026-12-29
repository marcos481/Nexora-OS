import os
import re
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

raw_url = os.getenv("DATABASE_URL", "").strip()
match = re.search(r"(postgres(?:ql)?://[^\s'\"]+)", raw_url)
if match:
    db_url = match.group(1)
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg://", 1)
    connect_args = {"connect_timeout": 15}
else:
    db_url = "sqlite:////tmp/nexora_os.db" if os.getenv("VERCEL") else "sqlite:///./nexora_os.db"
    connect_args = {"check_same_thread": False}

engine = create_engine(
    db_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=280,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
