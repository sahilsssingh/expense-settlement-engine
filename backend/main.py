from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text
from database import engine

from routes.auth import router as auth_router
from routes.users import router as users_router
from routes.groups import router as groups_router
from routes.invitations import router as invitations_router
from routes.expenses import router as expenses_router
from routes.settlements import router as settlements_router

from errors import register_error_handlers


app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(groups_router)
app.include_router(invitations_router)
app.include_router(expenses_router)
app.include_router(settlements_router)


@app.get("/health")
def check_health():
    return {"status":"ok"}

@app.get("/health/db")
def check_database():
    with engine.connect() as connection:
        value = connection.execute(text("SELECT 1")).scalar()
    return {"database": value}