from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from models import Expense, ExpenseShare, Membership, User
from schemas import ExpenseCreate, ExpenseResponse, ShareResponse
from services.group_service import find_membership, require_active_member, lock_group
from split_strategies import EqualSplit, ExactSplit, InvalidSplit
from collections import defaultdict


class InvalidParticipant(Exception):
    pass


def create_expense(
    session: Session, group_id: int, data: ExpenseCreate, user: User
) -> ExpenseResponse:
    lock_group(session, group_id)
    require_active_member(session, group_id, user)
    payer = find_membership(session, group_id, user.user_id)

    ids = [p.membership_id for p in data.participants]
    if len(set(ids)) != len(ids):
        raise InvalidParticipant("Duplicate participants are not allowed")

    for membership_id in ids:
        member = session.get(Membership, membership_id)
        if (
            member is None
            or member.group_id != group_id
            or member.joined_at is None
            or member.left_at is not None
        ):
            raise InvalidParticipant("Every participant must be an active member")

    if data.split_type == "equal":
        strategy = EqualSplit(ids)
    else:
        if any(p.amount_paise is None for p in data.participants):
            raise InvalidParticipant("Exact split needs an amount for everyone")
        strategy = ExactSplit(
            {p.membership_id: p.amount_paise for p in data.participants}
        )

    shares = strategy.calculate_shares(data.amount_paise)
    if sum(shares.values()) != data.amount_paise:
        raise InvalidSplit("Shares don't add up to the amount")

    try:
        expense = Expense(
            group_id=group_id,
            paid_by_membership_id=payer.membership_id,
            amount_paise=data.amount_paise,
            reason=data.reason,
        )
        session.add(expense)
        session.flush()

        for membership_id, share_paise in shares.items():
            session.add(
                ExpenseShare(
                    expense_id=expense.expense_id,
                    group_id=group_id,
                    participant_membership_id=membership_id,
                    share_paise=share_paise,
                )
            )
        session.commit()
    except Exception:
        session.rollback()
        raise

    return ExpenseResponse(
        expense_id=expense.expense_id,
        paid_by_membership_id=expense.paid_by_membership_id,
        amount_paise=expense.amount_paise,
        reason=expense.reason,
        created_at=expense.created_at,
        reverses_expense_id=expense.reverses_expense_id,
        shares=[
            ShareResponse(membership_id=m, share_paise=s) for m, s in shares.items()
        ],
    )



def list_expenses(session: Session, group_id: int, user: User) -> list[ExpenseResponse]:
    require_active_member(session, group_id, user)

    expenses = session.scalars(
        select(Expense).where(Expense.group_id == group_id)
        .order_by(Expense.expense_id.desc())
    )
    shares = session.scalars(
        select(ExpenseShare).where(ExpenseShare.group_id == group_id)
        .order_by(ExpenseShare.share_id)
    )

    shares_by_expense = defaultdict(list)
    for s in shares:
        shares_by_expense[s.expense_id].append(
            ShareResponse(membership_id=s.participant_membership_id, share_paise=s.share_paise)
        )

    return [
        ExpenseResponse(
            expense_id=e.expense_id,
            paid_by_membership_id=e.paid_by_membership_id,
            amount_paise=e.amount_paise,
            reason=e.reason,
            created_at=e.created_at,
            reverses_expense_id=e.reverses_expense_id,
            shares=shares_by_expense[e.expense_id],
        )
        for e in expenses
    ]


class ExpenseNotFound(Exception):
    pass


class NotPayer(Exception):
    pass


class ReversalNotAllowed(Exception):
    pass


def reverse_expense(session: Session, group_id: int, expense_id: int, user: User) -> ExpenseResponse:
    lock_group(session, group_id)
    require_active_member(session, group_id, user)

    original = session.get(Expense, expense_id)
    if original is None or original.group_id != group_id:
        raise ExpenseNotFound("Expense not found")
    if original.paid_by_membership_id != find_membership(session, group_id, user.user_id).membership_id:
        raise NotPayer("Only the payer can reverse this expense")
    if original.reverses_expense_id is not None:
        raise ReversalNotAllowed("A reversal can't be reversed")

    already = select(Expense).where(Expense.reverses_expense_id == expense_id)
    if session.scalar(already):
        raise ReversalNotAllowed("This expense is already reversed")

    shares = list(session.scalars(select(ExpenseShare).where(ExpenseShare.expense_id == expense_id)))
    for s in shares:
        member = session.get(Membership, s.participant_membership_id)
        if member.joined_at is None or member.left_at is not None:
            raise ReversalNotAllowed("Every participant must be active to reverse")

    try:
        reversal = Expense(
            group_id=group_id,
            paid_by_membership_id=original.paid_by_membership_id,
            amount_paise=-original.amount_paise,
            reason=original.reason,
            reverses_expense_id=expense_id,
        )
        session.add(reversal)
        session.flush()
        for s in shares:
            session.add(ExpenseShare(
                expense_id=reversal.expense_id,
                group_id=group_id,
                participant_membership_id=s.participant_membership_id,
                share_paise=-s.share_paise,
            ))
        session.commit()
    except IntegrityError:
        session.rollback()
        if session.scalar(already):         #for two req at the same time(db rejects one using unique constraints)
            raise ReversalNotAllowed("This expense is already reversed")
        raise

    return ExpenseResponse(
        expense_id=reversal.expense_id,
        paid_by_membership_id=reversal.paid_by_membership_id,
        amount_paise=reversal.amount_paise,
        reason=reversal.reason,
        created_at=reversal.created_at,
        reverses_expense_id=expense_id,
        shares=[ShareResponse(membership_id=s.participant_membership_id, share_paise=-s.share_paise) for s in shares],
    )