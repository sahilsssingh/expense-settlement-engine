from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_session
from schemas import RegisterRequest, UserResponse
from services.auth_service import UserAlreadyExists, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(data: RegisterRequest, session: Session = Depends(get_session)):
    try:
        return register_user(session, data)
    except UserAlreadyExists as error:
        raise HTTPException(status_code=409, detail=str(error))