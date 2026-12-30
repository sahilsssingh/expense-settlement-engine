import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import engine
from models import Expense, User
from schemas import ExpenseCreate, GroupCreate
from services.expense_service import create_expense
from services.group_service import create_group, find_membership
from split_strategies import EqualSplit


@pytest.fixture
def session():
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
            yield db
        transaction.rollback()


def test_failed_save_leaves_no_partial_data(session, monkeypatch):
    user = User(username="rollback_test", name="Test",
                email="rollback_test@example.com", password_hash="x")
    session.add(user)
    session.commit()
    group = create_group(session, GroupCreate(group_name="Test group"), user)
    payer = find_membership(session, group.group_id, user.user_id)

    monkeypatch.setattr(
        EqualSplit, "calculate_shares",
        lambda self, amount: {payer.membership_id: amount, 999999: 0},
    )
    data = ExpenseCreate(amount_paise=900, split_type="equal",
                         participants=[{"membership_id": payer.membership_id}])

    with pytest.raises(IntegrityError):
        create_expense(session, group.group_id, data, user)

    count = session.scalar(
        select(func.count()).select_from(Expense).where(Expense.group_id == group.group_id)
    )
    assert count == 0