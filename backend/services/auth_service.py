from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import User
from schemas import RegisterRequest
from security import hash_password


class UserAlreadyExists(Exception):
    pass


def register_user(session: Session, data: RegisterRequest) -> User:
    user = User(
        username=data.username,
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
    )
    session.add(user)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        problems = []
        if session.scalar(select(User).where(User.username == data.username)):
            problems.append("Username already taken")
        if session.scalar(select(User).where(User.email == data.email)):
            problems.append("Email already registered")
        if not problems:
            raise
        raise UserAlreadyExists(". ".join(problems))

    return user