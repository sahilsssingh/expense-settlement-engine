from sqlalchemy import select
from sqlalchemy.orm import Session

from models import Membership, User
from schemas import BalanceResponse, MyPlanResponse, PaymentResponse, PlanResponse
from services.balance_service import compute_net_balances
from services.group_service import find_membership, require_active_member
from simplify import simplify_debts


def rupees(paise: int) -> str:
    return f"₹{paise // 100}.{paise % 100:02d}"


def get_plan(session: Session, group_id: int, user: User) -> PlanResponse:
    require_active_member(session, group_id, user)

    computed = compute_net_balances(session, group_id)
    query = (
        select(Membership, User)
        .join(User, User.user_id == Membership.user_id)
        .where(Membership.group_id == group_id)
    )
    names, balances = {}, {}
    for membership, member in session.execute(query):
        member_id = membership.membership_id
        names[member_id] = member.name
        is_active = membership.joined_at is not None and membership.left_at is None
        if is_active or computed.get(member_id, 0) != 0:
            balances[member_id] = computed.get(member_id, 0)

    payments = simplify_debts(balances)

    remaining = dict(balances)
    steps = []
    for payer, receiver, amount in payments:
        steps.append(
            f"{names[payer]} owes {rupees(-remaining[payer])} and {names[receiver]} "
            f"is owed {rupees(remaining[receiver])}, the largest amounts left. "
            f"{names[payer]} pays {names[receiver]} {rupees(amount)}."
        )
        remaining[payer] += amount
        remaining[receiver] -= amount

    return PlanResponse(
        balances=[BalanceResponse(membership_id=m, net_paise=n) for m, n in balances.items()],
        payments=[PaymentResponse(payer_id=p, receiver_id=r, amount_paise=a) for p, r, a in payments],
        steps=steps,
    )


def get_my_plan(session: Session, group_id: int, user: User) -> MyPlanResponse:
    plan = get_plan(session, group_id, user)
    me = find_membership(session, group_id, user.user_id).membership_id
    return MyPlanResponse(
        net_paise=next(b.net_paise for b in plan.balances if b.membership_id == me),
        to_pay=[p for p in plan.payments if p.payer_id == me],
        to_receive=[p for p in plan.payments if p.receiver_id == me],
    )