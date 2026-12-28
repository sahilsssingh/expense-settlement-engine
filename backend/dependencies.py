from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_session
from models import User
from security import decode_access_token


def get_current_user(
    access_token: str | None = Cookie(default=None),
    session: Session = Depends(get_session),
) -> User:
    user = None
    if access_token is not None:
        user_id = decode_access_token(access_token)
        if user_id is not None:
            user = session.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    return user