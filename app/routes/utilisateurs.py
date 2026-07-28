from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User
from app.forms import UserForm
from app.decorators import admin_required
from app.services.audit_service import log_create, log_update, log_delete

utilisateurs_bp = Blueprint('utilisateurs', __name__, url_prefix='/utilisateurs')

@utilisateurs_bp.route('/')
@login_required
@admin_required
def liste():
    utilisateurs = User.query.order_by(User.nom).all()
    return render_template('utilisateurs/liste.html', utilisateurs=utilisateurs)

@utilisateurs_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
@admin_required
def ajouter():
    form = UserForm()
    if form.validate_on_submit():
        if not form.password.data or len(form.password.data) < 6:
            flash('Le mot de passe doit contenir au moins 6 caracteres', 'danger')
            return render_template('utilisateurs/form.html', form=form, titre='Ajouter un utilisateur')
        if User.query.filter_by(username=form.username.data).first():
            flash('Ce nom d\'utilisateur existe deja', 'danger')
            return render_template('utilisateurs/form.html', form=form, titre='Ajouter un utilisateur')
        user = User(username=form.username.data, email=form.email.data, nom=form.nom.data,
                   role=form.role.data, telephone=form.telephone.data, actif=form.actif.data)
        user.password = form.password.data
        db.session.add(user)
        db.session.commit()
        log_create(current_user.id, 'utilisateur', user.id, {'username': user.username, 'role': user.role})
        flash('Utilisateur ajoute', 'success')
        return redirect(url_for('utilisateurs.liste'))
    return render_template('utilisateurs/form.html', form=form, titre='Ajouter un utilisateur')

@utilisateurs_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def modifier(id):
    user = User.query.get_or_404(id)
    form = UserForm(obj=user)
    if form.validate_on_submit():
        form.populate_obj(user)
        if form.password.data:
            if len(form.password.data) < 6:
                flash('Le mot de passe doit contenir au moins 6 caracteres', 'danger')
                return render_template('utilisateurs/form.html', form=form, titre='Modifier un utilisateur')
            user.password = form.password.data
        db.session.commit()
        log_update(current_user.id, 'utilisateur', id, {'username': user.username})
        flash('Utilisateur modifie', 'success')
        return redirect(url_for('utilisateurs.liste'))
    return render_template('utilisateurs/form.html', form=form, titre='Modifier un utilisateur')

@utilisateurs_bp.route('/supprimer/<int:id>')
@login_required
@admin_required
def supprimer(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('Vous ne pouvez pas vous desactiver vous-meme', 'danger')
        return redirect(url_for('utilisateurs.liste'))
    if user.role == 'admin':
        admin_count = User.query.filter_by(role='admin', actif=True).count()
        if admin_count <= 1:
            flash('Impossible de desactiver le dernier administrateur', 'danger')
            return redirect(url_for('utilisateurs.liste'))
    user.actif = False
    db.session.commit()
    log_delete(current_user.id, 'utilisateur', id, {'username': user.username})
    flash('Utilisateur desactive', 'success')
    return redirect(url_for('utilisateurs.liste'))
