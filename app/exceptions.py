from fastapi import Request
from fastapi.responses import JSONResponse


class GroupNotFoundError(LookupError):
    """Raised when a requested group ID does not exist."""


class ValidationError(ValueError):
    """Raised when request input violates domain rules."""


async def group_not_found_handler(_request: Request, exc: GroupNotFoundError) -> JSONResponse:
    """Return HTTP 404 for missing group lookups."""
    return JSONResponse(status_code=404, content={"detail": str(exc) or "Group not found"})


async def validation_error_handler(_request: Request, exc: ValidationError) -> JSONResponse:
    """Return HTTP 422 for domain validation errors."""
    return JSONResponse(status_code=422, content={"detail": str(exc) or "Invalid input"})
