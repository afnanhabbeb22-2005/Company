from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import AuditLog, Notification


async def log_audit(
    db: AsyncSession,
    actor_user_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Optional[Any] = None,
    old_values: Optional[dict] = None,
    new_values: Optional[dict] = None,
    ip_address: Optional[str] = None,
) -> None:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        old_values=old_values,
        new_values=new_values,
        ip_address=ip_address,
    )
    db.add(entry)


async def create_notification(
    db: AsyncSession,
    recipient_user_id: int,
    title: str,
    message: str,
    category: str = "system",
) -> None:
    notif = Notification(
        recipient_user_id=recipient_user_id,
        title=title,
        message=message,
        category=category,
    )
    db.add(notif)
