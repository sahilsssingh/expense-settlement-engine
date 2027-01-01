from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import Expense, ExpenseShare, Settlement


def compute_net_balances(session: Session, group_id: int) -> dict[int, int]:
    balances = defaultdict(int)

    def apply(model, member_column, amount_column, sign):
        query = (
            select(member_column, func.sum(amount_column))
            .where(model.group_id == group_id)
            .group_by(member_column)
        )
        for member_id, total in session.execute(query):
            balances[member_id] += sign * total

    apply(Expense, Expense.paid_by_membership_id, Expense.amount_paise, +1)
    apply(ExpenseShare, ExpenseShare.participant_membership_id, ExpenseShare.share_paise, -1)
    apply(Settlement, Settlement.payer_membership_id, Settlement.amount_paise, +1)
    apply(Settlement, Settlement.receiver_membership_id, Settlement.amount_paise, -1)

    return dict(balances)