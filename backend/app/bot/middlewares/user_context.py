from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.repositories.content_repo import ContentRepository
from app.repositories.supabase_client import get_supabase_admin
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.user_service import UserService


class UserContextMiddleware(BaseMiddleware):
    """Injects repositories and services into aiogram handler data."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        db = get_supabase_admin()
        user_repo = UserRepository(db)
        content_repo = ContentRepository(db)
        audit_service = AuditService(db)
        user_service = UserService(user_repo, audit_service)

        data["db"] = db
        data["user_repo"] = user_repo
        data["content_repo"] = content_repo
        data["user_service"] = user_service
        return await handler(event, data)
