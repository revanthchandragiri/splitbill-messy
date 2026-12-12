from fastapi import FastAPI

from app.exceptions import (
    GroupNotFoundError,
    ValidationError,
    group_not_found_handler,
    validation_error_handler,
)
from app.routes_expenses import router as expenses_router
from app.routes_groups import router as groups_router


def create_app() -> FastAPI:
    """Create and configure the SplitBill FastAPI application."""
    application = FastAPI(title="SplitBill")
    application.add_exception_handler(GroupNotFoundError, group_not_found_handler)
    application.add_exception_handler(ValidationError, validation_error_handler)
    application.include_router(groups_router)
    application.include_router(expenses_router)
    return application
