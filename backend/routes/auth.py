import os

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from database import get_session
from schemas import LoginRequest, RegisterRequest, UserResponse
from security import TOKEN_EXPIRE_MINUTES
from services.auth_service import (
    InvalidCredentials,
    UserAlreadyExists,
    login_user,
    register_user,
)

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: RegisterRequest, session: Session = Depends(get_session)):
    try:
        return register_user(session, data)
    except UserAlreadyExists as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.post("/login", status_code=204)
def login(data: LoginRequest, response: Response, session: Session = Depends(get_session)):
    try:
        token = login_user(session, data)
    except InvalidCredentials as error:
        raise HTTPException(status_code=401, detail=str(error))

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        max_age=TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(
        "access_token", httponly=True, samesite="lax", secure=COOKIE_SECURE
    )