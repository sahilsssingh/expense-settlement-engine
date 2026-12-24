from database import engine
from sqlalchemy import text

with engine.connect() as connection:
    result = connection.execute(text("SELECT CURRENT_DATE"))
    print(result.scalar())