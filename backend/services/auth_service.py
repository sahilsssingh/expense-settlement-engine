from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import User
from schemas import LoginRequest, RegisterRequest
from security import create_access_token, hash_password, verify_password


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



class InvalidCredentials(Exception):
    pass


def login_user(session: Session, data: LoginRequest) -> str:
    user = session.scalar(select(User).where(User.username == data.username))

    if user is None or not verify_password(user.password_hash, data.password):
        raise InvalidCredentials("Wrong username or password")

    return create_access_token(user.user_id)