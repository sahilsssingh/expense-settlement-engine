from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text
from database import engine

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def check_health():
    return {"status":"ok"}

@app.get("/health/db")
def check_database():
    with engine.connect() as connection:
        value = connection.execute(text("SELECT 1")).scalar()
    return {"database": value}