from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app import db
from app.models import User, Notification

techniciens_bp = Blueprint('techniciens', __name__, url_prefix='/techniciens')

@techniciens_bp.route('/')
@login_required
def liste():
    techniciens = User.query.filter_by(role='technicien').order_by(User.nom).all()
    return render_template('techniciens/liste.html', techniciens=techniciens)
