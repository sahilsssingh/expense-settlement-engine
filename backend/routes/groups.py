from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from dependencies import get_current_user
from models import User
from schemas import AddMemberRequest, GroupCreate, GroupResponse, MemberResponse
from services.group_service import create_group, invite_member, list_my_groups, accept_invitation, get_group, list_members, leave_group

router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupResponse, status_code=201)
def create(
    data: GroupCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return create_group(session, data, current_user)


@router.get("", response_model=list[GroupResponse])
def list_groups(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return list_my_groups(session, current_user)


@router.post("/{group_id}/members", response_model=MemberResponse, status_code=201)
def invite(
    group_id: int,
    data: AddMemberRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return invite_member(session, group_id, data, current_user)


@router.post("/{group_id}/members/me/accept", response_model=GroupResponse)
def accept(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return accept_invitation(session, group_id, current_user)


@router.get("/{group_id}", response_model=GroupResponse)
def details(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return get_group(session, group_id, current_user)


@router.get("/{group_id}/members", response_model=list[MemberResponse])
def members(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return list_members(session, group_id, current_user)



@router.post("/{group_id}/members/me/leave")
def leave(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    leave_group(session, group_id, current_user)
    return {"detail": "You left the group"}