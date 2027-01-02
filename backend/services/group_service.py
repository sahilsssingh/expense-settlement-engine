from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from models import Group, Membership, User
from schemas import AddMemberRequest, GroupCreate, MemberResponse
from services.balance_service import compute_net_balances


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



class GroupNotFound(Exception):
    pass


class NotGroupMember(Exception):
    pass


class UserNotFound(Exception):
    pass


class AlreadyMember(Exception):
    pass


def find_membership(session: Session, group_id: int, user_id: int) -> Membership | None:
    return session.scalar(
        select(Membership).where(
            Membership.group_id == group_id, Membership.user_id == user_id
        )
    )


def require_active_member(session: Session, group_id: int, user: User) -> None:
    if session.get(Group, group_id) is None:
        raise GroupNotFound("Group not found")
    membership = find_membership(session, group_id, user.user_id)
    if membership is None or membership.joined_at is None or membership.left_at is not None:
        raise NotGroupMember("You are not a member of this group")


def invite_member(
    session: Session, group_id: int, data: AddMemberRequest, current_user: User
) -> MemberResponse:
    require_active_member(session, group_id, current_user)

    invitee = session.scalar(select(User).where(User.username == data.username))
    if invitee is None:
        raise UserNotFound("No user with that username")

    membership = find_membership(session, group_id, invitee.user_id)
    if membership is None:
        membership = Membership(user_id=invitee.user_id, group_id=group_id)
        session.add(membership)
    elif membership.left_at is None:
        raise AlreadyMember("Already a member or already invited")
    else:
        membership.joined_at = None
        membership.left_at = None

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        if find_membership(session, group_id, invitee.user_id) is None:
            raise
        raise AlreadyMember("Already a member or already invited")

    return MemberResponse(
        membership_id=membership.membership_id,
        user_id=invitee.user_id,
        username=invitee.username,
        name=invitee.name,
        status="invited",
    )



class NoInvitation(Exception):
    pass


def list_invitations(session: Session, user: User) -> list[Group]:
    query = (
        select(Group)
        .join(Membership, Membership.group_id == Group.group_id)
        .where(
            Membership.user_id == user.user_id,
            Membership.joined_at.is_(None),
            Membership.left_at.is_(None),
        )
        .order_by(Group.group_id)
    )
    return list(session.scalars(query))


def accept_invitation(session: Session, group_id: int, user: User) -> Group:
    membership = find_membership(session, group_id, user.user_id)
    if membership is None or membership.left_at is not None:
        raise NoInvitation("No pending invitation")
    if membership.joined_at is not None:
        raise AlreadyMember("You are already a member")

    membership.joined_at = func.now()
    session.commit()
    return session.get(Group, group_id)



def get_group(session: Session, group_id: int, user: User) -> Group:
    require_active_member(session, group_id, user)
    return session.get(Group, group_id)


def member_status(membership: Membership) -> str:
    if membership.left_at is not None:
        return "left"
    if membership.joined_at is None:
        return "invited"
    return "active"


def list_members(session: Session, group_id: int, user: User) -> list[MemberResponse]:
    require_active_member(session, group_id, user)
    query = (
        select(Membership, User)
        .join(User, User.user_id == Membership.user_id)
        .where(Membership.group_id == group_id)
        .order_by(Membership.membership_id)
    )
    return [
        MemberResponse(
            membership_id=membership.membership_id,
            user_id=member.user_id,
            username=member.username,
            name=member.name,
            status=member_status(membership),
        )
        for membership, member in session.execute(query)
    ]   



def lock_group(session: Session, group_id: int) -> None:
    session.execute(
        select(Group.group_id).where(Group.group_id == group_id).with_for_update()
    )



class BalanceNotZero(Exception):
    pass


def leave_group(session: Session, group_id: int, user: User) -> None:
    lock_group(session, group_id)
    require_active_member(session, group_id, user)
    membership = find_membership(session, group_id, user.user_id)

    if compute_net_balances(session, group_id).get(membership.membership_id, 0) != 0:
        raise BalanceNotZero("Settle your balance before leaving")

    membership.left_at = func.now()
    session.commit()