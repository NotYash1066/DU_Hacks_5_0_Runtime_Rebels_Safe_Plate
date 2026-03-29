import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import DATABASE_URL
from app.db.models import Base, Preference, Profile, Scan

TESTING = bool(os.getenv("PYTEST_CURRENT_TEST")) or os.getenv("SAFE_PLATE_TESTING") == "1"

database_url = DATABASE_URL
connect_args = {}
engine_kwargs = {"future": True}

if TESTING:
    database_url = "sqlite+pysqlite:///:memory:"
    connect_args = {"check_same_thread": False}
    engine_kwargs["poolclass"] = StaticPool
elif database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(database_url, connect_args=connect_args, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def initialize_database():
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as session:
        testing = TESTING or bool(os.getenv("PYTEST_CURRENT_TEST")) or os.getenv("SAFE_PLATE_TESTING") == "1"
        if testing:
            session.query(Scan).delete()

        profile = session.query(Profile).filter(Profile.slug == "local-default").one_or_none()
        if profile is None:
            profile = Profile(slug="local-default", display_name="Local Profile")
            session.add(profile)
            session.flush()

        if profile.preference is None:
            session.add(Preference(profile_id=profile.id, allergies=[], dietary_restrictions=[]))

        session.commit()
