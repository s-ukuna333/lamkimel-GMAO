from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import MaintenancePreventive, Equipement, Intervention
from app.forms import MaintenancesForm
from app.services.audit_service import log_create, log_update, log_delete
from datetime import datetime, timedelta

maintenances_bp = Blueprint('maintenances', __name__, url_prefix='/maintenances')

@maintenances_bp.route('/')
@login_required
def liste():
    maintenances = MaintenancePreventive.query.options(
        db.joinedload(MaintenancePreventive.equipement)
    ).order_by(MaintenancePreventive.prochaine_date).all()
    return render_template('maintenances/liste.html', maintenances=maintenances)

@maintenances_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter():
    form = MaintenancesForm()
    form.equipement_id.choices = [(e.id, f'{e.nom} ({e.code})') for e in Equipement.query.filter_by(actif=True)]
    if form.validate_on_submit():
        mp = MaintenancePreventive(
            equipement_id=form.equipement_id.data, titre=form.titre.data,
            description=form.description.data, type=form.type.data,
            periode_jours=form.periode_jours.data, prochaine_date=form.prochaine_date.data,
            actif=form.actif.data
        )
        db.session.add(mp)
        db.session.commit()
        log_create(current_user.id, 'maintenance_preventive', mp.id, {'titre': mp.titre, 'equipement_id': mp.equipement_id})
        flash('Maintenance preventive ajoutee', 'success')
        return redirect(url_for('maintenances.liste'))
    return render_template('maintenances/form.html', form=form, titre='Ajouter maintenance preventive')

@maintenances_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    mp = MaintenancePreventive.query.get_or_404(id)
    form = MaintenancesForm(obj=mp)
    form.equipement_id.choices = [(e.id, f'{e.nom} ({e.code})') for e in Equipement.query.filter_by(actif=True)]
    if form.validate_on_submit():
        form.populate_obj(mp)
        db.session.commit()
        log_update(current_user.id, 'maintenance_preventive', id, {'titre': mp.titre})
        flash('Maintenance modifiee', 'success')
        return redirect(url_for('maintenances.liste'))
    return render_template('maintenances/form.html', form=form, titre='Modifier maintenance preventive')

@maintenances_bp.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    mp = MaintenancePreventive.query.get_or_404(id)
    log_delete(current_user.id, 'maintenance_preventive', id, {'titre': mp.titre})
    db.session.delete(mp)
    db.session.commit()
    flash('Maintenance supprimee', 'success')
    return redirect(url_for('maintenances.liste'))

@maintenances_bp.route('/executer/<int:id>')
@login_required
def executer(id):
    mp = MaintenancePreventive.query.get_or_404(id)
    mp.derniere_execution = datetime.utcnow().date()
    mp.prochaine_date = mp.derniere_execution + timedelta(days=mp.periode_jours)
    inter = Intervention(
        titre=f'MP: {mp.titre}', description=mp.description,
        equipement_id=mp.equipement_id, type='preventive',
        statut='termine', date_debut=datetime.utcnow(), date_fin=datetime.utcnow()
    )
    db.session.add(inter)
    from app.services.audit_service import log_create
    log_create(current_user.id, 'intervention', None, {'from_maintenance': mp.id, 'titre': inter.titre})
    db.session.commit()
    flash('Maintenance executee et intervention creee', 'success')
    return redirect(url_for('maintenances.liste'))
