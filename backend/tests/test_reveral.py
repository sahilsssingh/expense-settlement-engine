import pytest
from sqlalchemy import func, select

from models import ExpenseShare, Membership, User
from schemas import ExpenseCreate, GroupCreate
from services.expense_service import ReversalNotAllowed, create_expense, reverse_expense
from services.group_service import create_group


def test_reversal_cancels_the_expense(session):
    payer = User(username="rev_payer", name="P", email="rev_payer@example.com", password_hash="x")
    friend = User(username="rev_friend", name="F", email="rev_friend@example.com", password_hash="x")
    session.add_all([payer, friend])
    session.commit()

    group = create_group(session, GroupCreate(group_name="Test"), payer)
    member = Membership(user_id=friend.user_id, group_id=group.group_id, joined_at=func.now())
    session.add(member)
    session.commit()

    data = ExpenseCreate(amount_paise=90000, split_type="equal",
                         participants=[{"membership_id": member.membership_id}])
    expense = create_expense(session, group.group_id, data, payer)
    reversal = reverse_expense(session, group.group_id, expense.expense_id, payer)

    assert reversal.amount_paise == -90000
    total = session.scalar(
        select(func.sum(ExpenseShare.share_paise))
        .where(ExpenseShare.participant_membership_id == member.membership_id)
    )
    assert total == 0

    with pytest.raises(ReversalNotAllowed):
        reverse_expense(session, group.group_id, expense.expense_id, payer)