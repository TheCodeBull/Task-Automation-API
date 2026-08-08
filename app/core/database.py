from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

# pool_pre_ping avoids the "MySQL server has gone away" error you get
# when a connection sits idle for a while and the DB drops it
engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency - gives each request its own DB session and
    makes sure it gets closed afterwards, even if the request throws."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
