from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class Group(Base):
    __tablename__ = "groups"

    group_id: Mapped[int] = mapped_column(primary_key=True)
    group_name: Mapped[str] = mapped_column(String(100))
    group_reason: Mapped[str | None] = mapped_column(String(500))


class Membership(Base):
    __tablename__ = "membership"
    __table_args__ = (
        UniqueConstraint("user_id", "group_id"),
        UniqueConstraint("membership_id", "group_id"),
    )

    membership_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id"))
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    left_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        ForeignKeyConstraint(
            ["paid_by_membership_id", "group_id"],
            ["membership.membership_id", "membership.group_id"],
        ),
        ForeignKeyConstraint(
            ["reverses_expense_id", "group_id"],
            ["expenses.expense_id", "expenses.group_id"],
        ),
        UniqueConstraint("expense_id", "group_id"),
        CheckConstraint(
            "(reverses_expense_id IS NULL AND amount_paise > 0) OR "
            "(reverses_expense_id IS NOT NULL AND amount_paise < 0)"
        ),
    )

    expense_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int]
    paid_by_membership_id: Mapped[int]
    amount_paise: Mapped[int]
    reason: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    reverses_expense_id: Mapped[int | None] = mapped_column(unique=True)


class ExpenseShare(Base):
    __tablename__ = "expense_shares"
    __table_args__ = (
        ForeignKeyConstraint(
            ["expense_id", "group_id"],
            ["expenses.expense_id", "expenses.group_id"],
        ),
        ForeignKeyConstraint(
            ["participant_membership_id", "group_id"],
            ["membership.membership_id", "membership.group_id"],
        ),
        UniqueConstraint("expense_id", "participant_membership_id"),
        CheckConstraint("share_paise <> 0"),
    )

    share_id: Mapped[int] = mapped_column(primary_key=True)
    expense_id: Mapped[int]
    group_id: Mapped[int]
    participant_membership_id: Mapped[int]
    share_paise: Mapped[int]


class Settlement(Base):
    __tablename__ = "settlements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["payer_membership_id", "group_id"],
            ["membership.membership_id", "membership.group_id"],
        ),
        ForeignKeyConstraint(
            ["receiver_membership_id", "group_id"],
            ["membership.membership_id", "membership.group_id"],
        ),
        CheckConstraint("amount_paise > 0"),
        CheckConstraint("payer_membership_id <> receiver_membership_id"),
    )

    settlement_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int]
    payer_membership_id: Mapped[int]
    receiver_membership_id: Mapped[int]
    amount_paise: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )