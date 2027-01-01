from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from services.expense_service import InvalidParticipant, ExpenseNotFound, NotPayer, ReversalNotAllowed
from split_strategies import InvalidSplit
from services.settlement_service import AmountTooHigh, InvalidPayment

from services.group_service import (
    AlreadyMember,
    GroupNotFound,
    NotGroupMember,
    UserNotFound,
    NoInvitation,
    BalanceNotZero
)

STATUS_CODES = {
    GroupNotFound: 404,
    UserNotFound: 404,
    NotGroupMember: 403,
    AlreadyMember: 409,
    NoInvitation: 404,
    InvalidParticipant: 422,
    InvalidSplit: 422,
    ExpenseNotFound: 404,
    NotPayer: 403,
    ReversalNotAllowed: 409,
    InvalidPayment: 422,
    AmountTooHigh: 409,
    BalanceNotZero: 409,
}


def handle_service_error(request: Request, error: Exception):
    status_code = STATUS_CODES[type(error)]
    return JSONResponse(status_code=status_code, content={"detail": str(error)})


def register_error_handlers(app: FastAPI):
    for error_class in STATUS_CODES:
        app.add_exception_handler(error_class, handle_service_error)