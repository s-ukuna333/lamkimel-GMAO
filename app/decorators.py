from functools import wraps
from flask_login import current_user

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.peut_gerer_utilisateurs():
            from flask import flash, redirect, url_for
            flash('Acces refuse. Droits administrateur requis.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated

def responsable_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ['admin', 'responsable']:
            from flask import flash, redirect, url_for
            flash('Acces refuse. Droits de responsable requis.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated
