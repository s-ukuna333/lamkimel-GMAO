from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Notification

notifications_bp = Blueprint('notifications', __name__, url_prefix='/notifications')

@notifications_bp.route('/')
@login_required
def liste():
    notifs = Notification.query.filter_by(utilisateur_id=current_user.id).order_by(Notification.date_creation.desc()).all()
    return render_template('notifications/liste.html', notifications=notifs)

@notifications_bp.route('/non-lues')
@login_required
def non_lues():
    count = Notification.query.filter_by(utilisateur_id=current_user.id, lu=False).count()
    notifs = Notification.query.filter_by(utilisateur_id=current_user.id, lu=False).order_by(Notification.date_creation.desc()).limit(5).all()
    items = [{'id': n.id, 'message': n.message, 'type': n.type, 'date': n.date_creation.strftime('%d/%m/%Y %H:%M')} for n in notifs]
    return jsonify({'count': count, 'notifications': items})

@notifications_bp.route('/marquer-lu/<int:id>', methods=['POST'])
@login_required
def marquer_lu(id):
    n = Notification.query.get_or_404(id)
    if n.utilisateur_id != current_user.id:
        return jsonify({'error': 'Acces refuse'}), 403
    n.lu = True
    db.session.commit()
    return jsonify({'success': True})

@notifications_bp.route('/marquer-tout-lu', methods=['POST'])
@login_required
def marquer_tout_lu():
    Notification.query.filter_by(utilisateur_id=current_user.id, lu=False).update({'lu': True})
    db.session.commit()
    return jsonify({'success': True})
