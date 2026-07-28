from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app import db, limiter
from app.models import User, Notification
from app.forms import LoginForm
from app.services.audit_service import log_login, log_logout

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute", methods=['POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.actif and user.verify_password(form.password.data):
            login_user(user)
            log_login(user.id, success=True)
            notif = Notification(utilisateur_id=user.id, message='Connexion reussie', type='info')
            db.session.add(notif)
            db.session.commit()
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        if user:
            log_login(user.id, success=False)
        flash('Nom d\'utilisateur ou mot de passe incorrect', 'danger')
    return render_template('login.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    log_logout(current_user.id)
    logout_user()
    flash('Vous avez ete deconnecte', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profil', methods=['GET', 'POST'])
@login_required
def profil():
    if request.method == 'POST':
        current_user.nom = request.form.get('nom', current_user.nom)
        current_user.email = request.form.get('email', current_user.email)
        current_user.telephone = request.form.get('telephone', current_user.telephone)
        pwd = request.form.get('password')
        if pwd:
            if len(pwd) < 6:
                flash('Le mot de passe doit contenir au moins 6 caracteres', 'danger')
                return render_template('profil.html')
            current_user.password = pwd
            session.regenerate()
        db.session.commit()
        flash('Profil mis a jour avec succes', 'success')
        return redirect(url_for('auth.profil'))
    return render_template('profil.html')
