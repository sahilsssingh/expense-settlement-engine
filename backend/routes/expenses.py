from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from dependencies import get_current_user
from models import User
from schemas import ExpenseCreate, ExpenseResponse
from services.expense_service import create_expense, list_expenses

router = APIRouter(prefix="/groups", tags=["expenses"])


@router.post("/{group_id}/expenses", response_model=ExpenseResponse, status_code=201)
def add_expense(
    group_id: int,
    data: ExpenseCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return create_expense(session, group_id, data, current_user)


@router.get("/{group_id}/expenses", response_model=list[ExpenseResponse])
def get_expenses(
    group_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return list_expenses(session, group_id, current_user)