from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Panne, Equipement, Intervention
from app.forms import PanneForm
from app.services.audit_service import log_create, log_update, log_delete
from datetime import datetime

pannes_bp = Blueprint('pannes', __name__, url_prefix='/pannes')

@pannes_bp.route('/')
@login_required
def liste():
    statut = request.args.get('statut')
    query = Panne.query.options(db.joinedload(Panne.equipement))
    if statut:
        query = query.filter_by(statut=statut)
    pannes = query.order_by(Panne.date_signalement.desc()).all()
    return render_template('pannes/liste.html', pannes=pannes)

@pannes_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter():
    form = PanneForm()
    form.equipement_id.choices = [(e.id, f'{e.nom} ({e.code})') for e in Equipement.query.filter_by(actif=True)]
    form.intervention_id.choices = [(0, 'Aucune')] + [(i.id, i.titre) for i in Intervention.query.filter_by(type='corrective')]
    if form.validate_on_submit():
        p = Panne(
            equipement_id=form.equipement_id.data, description=form.description.data,
            cause=form.cause.data, gravite=form.gravite.data, statut=form.statut.data,
            intervention_id=form.intervention_id.data if form.intervention_id.data and form.intervention_id.data > 0 else None
        )
        db.session.add(p)
        eq = Equipement.query.get(form.equipement_id.data)
        if eq and form.statut.data != 'resolue':
            eq.statut = 'en_panne'
        db.session.commit()
        log_create(current_user.id, 'panne', p.id, {'description': p.description[:50], 'gravite': p.gravite})
        flash('Panne signalee avec succes', 'success')
        return redirect(url_for('pannes.liste'))
    return render_template('pannes/form.html', form=form, titre='Signaler une panne')

@pannes_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    p = Panne.query.get_or_404(id)
    form = PanneForm(obj=p)
    form.equipement_id.choices = [(e.id, f'{e.nom} ({e.code})') for e in Equipement.query.filter_by(actif=True)]
    form.intervention_id.choices = [(0, 'Aucune')] + [(i.id, i.titre) for i in Intervention.query.filter_by(type='corrective')]
    if form.validate_on_submit():
        form.populate_obj(p)
        if form.statut.data == 'resolue' and p.statut != 'resolue':
            p.date_resolution = datetime.utcnow()
            eq = Equipement.query.get(p.equipement_id)
            if eq:
                eq.statut = 'operationnel'
        db.session.commit()
        log_update(current_user.id, 'panne', id, {'statut': p.statut})
        flash('Panne modifiee', 'success')
        return redirect(url_for('pannes.liste'))
    return render_template('pannes/form.html', form=form, titre='Modifier panne')

@pannes_bp.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    p = Panne.query.get_or_404(id)
    log_delete(current_user.id, 'panne', id, {'description': p.description[:50]})
    db.session.delete(p)
    db.session.commit()
    flash('Panne supprimee', 'success')
    return redirect(url_for('pannes.liste'))

@pannes_bp.route('/resoudre/<int:id>')
@login_required
def resoudre(id):
    p = Panne.query.get_or_404(id)
    p.statut = 'resolue'
    p.date_resolution = datetime.utcnow()
    eq = Equipement.query.get(p.equipement_id)
    if eq:
        eq.statut = 'operationnel'
    db.session.commit()
    log_update(current_user.id, 'panne', id, {'action': 'resoudre'})
    flash('Panne resolue', 'success')
    return redirect(url_for('pannes.liste'))
