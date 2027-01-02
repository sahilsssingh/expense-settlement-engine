from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Literal
from datetime import datetime


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    
    @field_validator("username", "email")
    @classmethod
    def make_lowercase(cls, value: str) -> str:
        return value.lower()


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    name: str
    email: str



class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def make_lowercase(cls, value: str) -> str:
        return value.lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"



class GroupCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    group_name: str = Field(min_length=1, max_length=100)
    group_reason: str | None = Field(default=None, max_length=500)


class GroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    group_id: int
    group_name: str
    group_reason: str | None



class AddMemberRequest(BaseModel):
    username: str = Field(min_length=1, max_length=30)

    @field_validator("username")
    @classmethod
    def make_lowercase(cls, value: str) -> str:
        return value.lower()


class MemberResponse(BaseModel):
    membership_id: int
    user_id: int
    username: str
    name: str
    status: Literal["invited", "active", "left"]



class Participant(BaseModel):
    membership_id: int
    amount_paise: int | None = None      # only for exact splits


class ExpenseCreate(BaseModel):
    amount_paise: int = Field(gt=0, le=2_000_000_000)
    reason: str | None = Field(default=None, max_length=200)
    split_type: Literal["equal", "exact"]
    participants: list[Participant] = Field(min_length=1, max_length=100)


class ShareResponse(BaseModel):
    membership_id: int
    share_paise: int


class ExpenseResponse(BaseModel):
    expense_id: int
    paid_by_membership_id: int
    amount_paise: int
    reason: str | None
    created_at: datetime
    reverses_expense_id: int | None
    shares: list[ShareResponse]



class BalanceResponse(BaseModel): #before the algo(One member's net balance)
    membership_id: int
    net_paise: int


class PaymentResponse(BaseModel): #after the algo(One "who pays whom, how much")
    payer_id: int
    receiver_id: int
    amount_paise: int


class PlanResponse(BaseModel):
    balances: list[BalanceResponse]
    payments: list[PaymentResponse]
    steps: list[str]


class MyPlanResponse(BaseModel):
    net_paise: int
    to_pay: list[PaymentResponse]
    to_receive: list[PaymentResponse]



class PaymentCreate(BaseModel):
    paid_by: int
    amount_paise: int = Field(gt=0, le=2_000_000_000)


class SettlementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    settlement_id: int
    payer_membership_id: int
    receiver_membership_id: int
    amount_paise: int
    created_at: datetime