from typing import Annotated

from fastapi import APIRouter, Depends

from app.db import get_group, insert_group
from app.exceptions import GroupNotFoundError
from app.models import GroupCreate, group_payload

router = APIRouter()


def get_existing_group(group_id: int) -> dict:
    """Fetch a group by ID or raise GroupNotFoundError."""
    group = get_group(group_id)
    if group is None:
        raise GroupNotFoundError("Group not found")
    return group


GroupDep = Annotated[dict, Depends(get_existing_group)]


@router.post("/groups", status_code=201)
def post_group(payload: GroupCreate) -> dict:
    """Create a new group with ordered participants."""
    group_id = insert_group(payload.name, payload.participants)
    return group_payload(group_id, payload.name, payload.participants)


@router.get("/groups/{group_id}")
def read_group(group: GroupDep) -> dict:
    """Return a group and its ordered participants."""
    return group
