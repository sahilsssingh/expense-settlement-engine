from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from dependencies import get_current_user
from models import User
from schemas import GroupResponse
from services.group_service import list_invitations

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.get("", response_model=list[GroupResponse])
def invitations(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return list_invitations(session, current_user)