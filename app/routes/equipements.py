from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Equipement, Fournisseur
from app.forms import EquipementForm
from app.services.audit_service import log_create, log_update, log_delete

equipements_bp = Blueprint('equipements', __name__, url_prefix='/equipements')

@equipements_bp.route('/')
@login_required
def liste():
    query = Equipement.query.filter_by(actif=True)
    statut = request.args.get('statut')
    recherche = request.args.get('recherche')
    if statut:
        query = query.filter_by(statut=statut)
    if recherche:
        query = query.filter(db.or_(Equipement.nom.contains(recherche), Equipement.code.contains(recherche)))
    equipements = query.order_by(Equipement.nom).all()
    return render_template('equipements/liste.html', equipements=equipements)

@equipements_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter():
    form = EquipementForm()
    form.fournisseur_id.choices = [(0, 'Aucun')] + [(f.id, f.nom) for f in Fournisseur.query.filter_by(actif=True)]
    if form.validate_on_submit():
        eq = Equipement(
            nom=form.nom.data, code=form.code.data, type=form.type.data,
            marque=form.marque.data, modele=form.modele.data, numero_serie=form.numero_serie.data,
            localisation=form.localisation.data, date_installation=form.date_installation.data,
            statut=form.statut.data, description=form.description.data,
            fournisseur_id=form.fournisseur_id.data if form.fournisseur_id.data and form.fournisseur_id.data > 0 else None
        )
        db.session.add(eq)
        db.session.commit()
        log_create(current_user.id, 'equipement', eq.id, {'nom': eq.nom, 'code': eq.code})
        flash('Equipement ajoute avec succes', 'success')
        return redirect(url_for('equipements.liste'))
    return render_template('equipements/form.html', form=form, titre='Ajouter un equipement')

@equipements_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    eq = Equipement.query.get_or_404(id)
    form = EquipementForm(obj=eq)
    form.fournisseur_id.choices = [(0, 'Aucun')] + [(f.id, f.nom) for f in Fournisseur.query.filter_by(actif=True)]
    if form.validate_on_submit():
        form.populate_obj(eq)
        eq.fournisseur_id = form.fournisseur_id.data if form.fournisseur_id.data and form.fournisseur_id.data > 0 else None
        db.session.commit()
        log_update(current_user.id, 'equipement', id, {'nom': eq.nom})
        flash('Equipement modifie avec succes', 'success')
        return redirect(url_for('equipements.liste'))
    if not form.fournisseur_id.data:
        form.fournisseur_id.data = 0
    return render_template('equipements/form.html', form=form, titre='Modifier un equipement')

@equipements_bp.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    eq = Equipement.query.get_or_404(id)
    eq.actif = False
    db.session.commit()
    log_delete(current_user.id, 'equipement', id, {'nom': eq.nom, 'code': eq.code})
    flash('Equipement supprime avec succes', 'success')
    return redirect(url_for('equipements.liste'))

@equipements_bp.route('/details/<int:id>')
@login_required
def details(id):
    eq = Equipement.query.options(
        db.joinedload(Equipement.fournisseur),
        db.joinedload(Equipement.documents)
    ).get_or_404(id)
    return render_template('equipements/details.html', equipement=eq)
