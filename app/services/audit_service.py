import json
from datetime import datetime
from flask import request
from app import db
from app.models import AuditLog

def log_action(user_id, action, resource_type, resource_id=None, details=None, ip_address=None):
    if not ip_address:
        ip_address = request.remote_addr if request else 'unknown'
    if isinstance(details, dict):
        details = json.dumps(details, ensure_ascii=False, default=str)
    log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id else None,
        details=details,
        ip_address=ip_address,
        user_agent=request.user_agent.string if request and request.user_agent else None
    )
    db.session.add(log)
    db.session.commit()
    return log

def log_create(user_id, resource_type, resource_id, details=None):
    return log_action(user_id, 'create', resource_type, resource_id, details)

def log_update(user_id, resource_type, resource_id, details=None):
    return log_action(user_id, 'update', resource_type, resource_id, details)

def log_delete(user_id, resource_type, resource_id, details=None):
    return log_action(user_id, 'delete', resource_type, resource_id, details)

def log_login(user_id, success=True):
    return log_action(user_id, 'login' if success else 'login_failed', 'auth', None, {'success': success})

def log_logout(user_id):
    return log_action(user_id, 'logout', 'auth')
