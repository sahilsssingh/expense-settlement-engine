from dotenv import load_dotenv
import os
from sqlalchemy import create_engine

from sqlalchemy.orm import sessionmaker


load_dotenv()
db_url = os.getenv("DATABASE_URL")
engine = create_engine(db_url, pool_pre_ping=True)


SessionLocal = sessionmaker(bind=engine)

def get_session():
    with SessionLocal() as session:
        yield session