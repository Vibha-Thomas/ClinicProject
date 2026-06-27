"""
audit_service.py — Lightweight audit logging helper.

Call log_action() anywhere in routes to record user activity.
Never raises — audit failures are logged as warnings only.
"""
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def log_action(
    action: str,
    entity_type: str = None,
    entity_id: int = None,
    entity_name: str = None,
    details: str = None,
) -> None:
    """
    Write an audit log entry to the database.

    Parameters
    ----------
    action      : dot-namespaced action, e.g. "patient.edit", "file.upload"
    entity_type : table/model name, e.g. "patient", "visit_file"
    entity_id   : primary key of the affected record
    entity_name : human-readable label, e.g. patient name or filename
    details     : optional free-text context
    """
    try:
        from app import db
        from app.models.audit_log import AuditLog

        # Resolve current user safely (works inside and outside request context)
        username = "system"
        ip = None
        try:
            from flask_login import current_user
            if current_user and current_user.is_authenticated:
                username = current_user.username
        except Exception:
            pass

        try:
            from flask import request as _req
            ip = _req.remote_addr
        except Exception:
            pass

        entry = AuditLog(
            timestamp=datetime.utcnow(),
            user=username,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            details=details,
            ip_address=ip,
        )
        db.session.add(entry)
        # Do NOT commit here — caller's transaction will commit it together
        # with the main change, giving atomic audit + action.
        db.session.flush()

    except Exception as exc:
        logger.warning("Audit log write failed: %s", exc)
