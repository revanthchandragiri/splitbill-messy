from pydantic import BaseModel, Field, field_validator

from app.currency_utils import format_paise, parse_rupees_to_paise


def _clean_non_empty_name(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string.")
    return value.strip()


def _clean_unique_people(people: object, label: str) -> list[str]:
    if not isinstance(people, list) or not people:
        raise ValueError(f"{label} must be a non-empty list.")
    cleaned: list[str] = []
    seen: set[str] = set()
    for person in people:
        name = _clean_non_empty_name(person, "Participant")
        if name in seen:
            raise ValueError(f"Duplicate participant: {name}")
        seen.add(name)
        cleaned.append(name)
    return cleaned


class GroupCreate(BaseModel):
    """Request schema for creating a split-bill group."""

    name: str
    participants: list[str] = Field(min_length=1)

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> str:
        return _clean_non_empty_name(value, "Group name")

    @field_validator("participants", mode="before")
    @classmethod
    def validate_participants(cls, value: object) -> list[str]:
        return _clean_unique_people(value, "Participants")


class ExpenseCreate(BaseModel):
    """Request schema for adding an expense to a group."""

    payer: str
    amount: str
    description: str = ""
    participants: list[str] | None = None

    @field_validator("payer", mode="before")
    @classmethod
    def validate_payer(cls, value: object) -> str:
        return _clean_non_empty_name(value, "Payer")

    @field_validator("amount", mode="before")
    @classmethod
    def validate_amount(cls, value: object) -> str:
        return format_paise(parse_rupees_to_paise(value))

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value: object) -> str:
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ValueError("Description must be a string.")
        return value.strip()

    @field_validator("participants", mode="before")
    @classmethod
    def validate_participants(cls, value: object) -> list[str] | None:
        if value is None:
            return None
        return _clean_unique_people(value, "Participants")


def group_payload(group_id: int, name: str, participants: list[str]) -> dict:
    """Build a JSON-serializable group response dict."""
    return {"id": group_id, "name": name, "participants": list(participants)}


def expense_payload(
    expense_id: int,
    payer: str,
    amount: str,
    description: str,
    participants: list[str],
) -> dict:
    """Build a JSON-serializable expense response dict."""
    return {
        "id": expense_id,
        "payer": payer,
        "amount": amount,
        "description": description,
        "participants": list(participants),
    }


def transfer_payload(frm: str, to: str, amount: str) -> dict[str, str]:
    """Build a JSON-serializable settlement transfer dict."""
    return {"from": frm, "to": to, "amount": amount}
