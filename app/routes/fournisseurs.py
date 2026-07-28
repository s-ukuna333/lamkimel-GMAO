from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Fournisseur
from app.forms import FournisseurForm
from app.services.audit_service import log_create, log_update, log_delete

fournisseurs_bp = Blueprint('fournisseurs', __name__, url_prefix='/fournisseurs')

@fournisseurs_bp.route('/')
@login_required
def liste():
    fournisseurs = Fournisseur.query.filter_by(actif=True).order_by(Fournisseur.nom).all()
    return render_template('fournisseurs/liste.html', fournisseurs=fournisseurs)

@fournisseurs_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter():
    form = FournisseurForm()
    if form.validate_on_submit():
        f = Fournisseur(nom=form.nom.data, contact=form.contact.data, email=form.email.data,
                       telephone=form.telephone.data, adresse=form.adresse.data, site_web=form.site_web.data)
        db.session.add(f)
        db.session.commit()
        log_create(current_user.id, 'fournisseur', f.id, {'nom': f.nom})
        flash('Fournisseur ajoute', 'success')
        return redirect(url_for('fournisseurs.liste'))
    return render_template('fournisseurs/form.html', form=form, titre='Ajouter un fournisseur')

@fournisseurs_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    f = Fournisseur.query.get_or_404(id)
    form = FournisseurForm(obj=f)
    if form.validate_on_submit():
        form.populate_obj(f)
        db.session.commit()
        log_update(current_user.id, 'fournisseur', id, {'nom': f.nom})
        flash('Fournisseur modifie', 'success')
        return redirect(url_for('fournisseurs.liste'))
    return render_template('fournisseurs/form.html', form=form, titre='Modifier un fournisseur')

@fournisseurs_bp.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    f = Fournisseur.query.get_or_404(id)
    f.actif = False
    db.session.commit()
    log_delete(current_user.id, 'fournisseur', id, {'nom': f.nom})
    flash('Fournisseur supprime', 'success')
    return redirect(url_for('fournisseurs.liste'))

@fournisseurs_bp.route('/details/<int:id>')
@login_required
def details(id):
    f = Fournisseur.query.options(
        db.joinedload(Fournisseur.equipements),
        db.joinedload(Fournisseur.pieces)
    ).get_or_404(id)
    return render_template('fournisseurs/details.html', fournisseur=f)
