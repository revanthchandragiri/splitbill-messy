from fastapi import APIRouter, Depends

from app.db import insert_expense, list_expenses
from app.exceptions import ValidationError
from app.models import ExpenseCreate, expense_payload
from app.notifications import format_summary
from app.routes_groups import get_existing_group
from app.settlement_engine import settle

router = APIRouter()


def _resolve_participants(payload: ExpenseCreate, members: list[str]) -> list[str]:
    """Validate payer and expense participants against group members."""
    member_set = set(members)
    if payload.payer not in member_set:
        raise ValidationError(f"Unknown payer: {payload.payer}")
    if payload.participants is None:
        return list(members)
    unknown = [person for person in payload.participants if person not in member_set]
    if unknown:
        raise ValidationError(f"Unknown participant: {unknown[0]}")
    return list(payload.participants)


@router.post("/groups/{group_id}/expenses", status_code=201)
def post_expense(
    payload: ExpenseCreate,
    group: dict = Depends(get_existing_group),
) -> dict:
    """Record an expense for an existing group."""
    participants = _resolve_participants(payload, group["participants"])
    expense_id = insert_expense(
        group["id"],
        payload.payer,
        payload.amount,
        payload.description,
        participants,
    )
    return expense_payload(
        expense_id,
        payload.payer,
        payload.amount,
        payload.description,
        participants,
    )


@router.get("/groups/{group_id}/settlement")
def read_settlement(group: dict = Depends(get_existing_group)) -> dict:
    """Calculate settlement transfers for an existing group."""
    expenses = list_expenses(group["id"])
    return {"transfers": settle(expenses, group["participants"])}


@router.get("/groups/{group_id}/summary")
def read_summary(group: dict = Depends(get_existing_group)) -> dict:
    """Return a formatted text summary of settlement transfers for a group."""
    transfers = settle(list_expenses(group["id"]), group["participants"])
    return {"summary": format_summary(group["name"], transfers)}
