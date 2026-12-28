from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import Group, Membership, User
from schemas import GroupCreate


def create_group(session: Session, data: GroupCreate, user: User) -> Group:
    group = Group(group_name=data.group_name, group_reason=data.group_reason)
    session.add(group)
    session.flush()

    membership = Membership(
        user_id=user.user_id, group_id=group.group_id, joined_at=func.now()
    )
    session.add(membership)
    session.commit()
    return group


def list_my_groups(session: Session, user: User) -> list[Group]:
    query = (
        select(Group)
        .join(Membership, Membership.group_id == Group.group_id)
        .where(
            Membership.user_id == user.user_id,
            Membership.joined_at.is_not(None),
            Membership.left_at.is_(None),
        )
        .order_by(Group.group_id)
    )
    return list(session.scalars(query))