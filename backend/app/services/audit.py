import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session


def log_audit(
    db: Session,
    actor_id: int,
    entity_type: str,
    entity_id: int,
    action: str,
    old_value: dict[str, Any] | None = None,
    new_value: dict[str, Any] | None = None,
    reason: str | None = None,
) -> None:
    db.execute(
        text(
            """
            INSERT INTO audit_log (actor_id, entity_type, entity_id, action, old_value, new_value, reason)
            VALUES (:actor_id, :entity_type, :entity_id, :action, CAST(:old_val AS JSONB), CAST(:new_val AS JSONB), :reason)
            """
        ),
        {
            "actor_id": actor_id,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "action": action,
            "old_val": json.dumps(old_value) if old_value is not None else None,
            "new_val": json.dumps(new_value) if new_value is not None else None,
            "reason": reason,
        },
    )
