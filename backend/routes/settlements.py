from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from dependencies import get_current_user
from models import User
from schemas import MyPlanResponse, PaymentCreate, PlanResponse, SettlementResponse
from services.settlement_service import get_my_plan, get_plan, record_payment, list_payments

router = APIRouter(prefix="/groups", tags=["settlements"])


@router.get("/{group_id}/settlement", response_model=PlanResponse)
def full_plan(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return get_plan(session, group_id, current_user)


@router.get("/{group_id}/settlement/me", response_model=MyPlanResponse)
def my_plan(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return get_my_plan(session, group_id, current_user)



@router.post("/{group_id}/settlements", response_model=SettlementResponse, status_code=201)
def add_payment(
    group_id: int,
    data: PaymentCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return record_payment(session, group_id, data, current_user)



@router.get("/{group_id}/settlements", response_model=list[SettlementResponse])
def payments(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return list_payments(session, group_id, current_user)