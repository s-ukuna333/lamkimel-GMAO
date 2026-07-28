from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Intervention, Equipement, User, InterventionPiece, PieceRechange, MouvementStock, Panne, Fournisseur
from app.forms import InterventionForm
from datetime import datetime

interventions_bp = Blueprint('interventions', __name__, url_prefix='/interventions')

@interventions_bp.route('/')
@login_required
def liste():
    page = request.args.get('page', 1, type=int)
    query = Intervention.query.options(db.joinedload(Intervention.equipement), db.joinedload(Intervention.technicien_user))
    statut = request.args.get('statut')
    equipement_id = request.args.get('equipement_id', type=int)
    recherche = request.args.get('recherche')
    if statut:
        query = query.filter_by(statut=statut)
    if equipement_id:
        query = query.filter_by(equipement_id=equipement_id)
    if recherche:
        query = query.filter(Intervention.titre.contains(recherche))
    interventions = query.order_by(Intervention.date_creation.desc()).all()
    equipements = Equipement.query.filter_by(actif=True).all()
    return render_template('interventions/liste.html', interventions=interventions, equipements=equipements)

@interventions_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter():
    form = InterventionForm()
    form.equipement_id.choices = [(e.id, f'{e.nom} ({e.code})') for e in Equipement.query.filter_by(actif=True)]
    form.technicien_id.choices = [(0, 'Non assigne')] + [(u.id, u.nom) for u in User.query.filter_by(actif=True)]
    if form.validate_on_submit():
        inter = Intervention(
            titre=form.titre.data, description=form.description.data,
            equipement_id=form.equipement_id.data,
            technicien_id=form.technicien_id.data if form.technicien_id.data and form.technicien_id.data > 0 else None,
            priorite=form.priorite.data, statut=form.statut.data, type=form.type.data,
            cout_main_oeuvre=form.cout_main_oeuvre.data, cout_pieces=form.cout_pieces.data,
            duree=form.duree.data, notes=form.notes.data
        )
        db.session.add(inter)
        db.session.commit()
        from app.services.audit_service import log_create
        log_create(current_user.id, 'intervention', inter.id, {'titre': inter.titre, 'equipement_id': inter.equipement_id})
        if form.type.data == 'corrective':
            panne = Panne(equipement_id=form.equipement_id.data, intervention_id=inter.id,
                         description=f'Intervention corrective: {form.titre.data}', statut='resolue')
            db.session.add(panne)
            eq = Equipement.query.get(form.equipement_id.data)
            if eq:
                eq.statut = 'operationnel'
            db.session.commit()
        flash('Intervention creee avec succes', 'success')
        return redirect(url_for('interventions.liste'))
    return render_template('interventions/form.html', form=form, titre='Nouvelle intervention')

@interventions_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    inter = Intervention.query.get_or_404(id)
    form = InterventionForm(obj=inter)
    form.equipement_id.choices = [(e.id, f'{e.nom} ({e.code})') for e in Equipement.query.filter_by(actif=True)]
    form.technicien_id.choices = [(0, 'Non assigne')] + [(u.id, u.nom) for u in User.query.filter_by(actif=True)]
    if form.validate_on_submit():
        old_statut = inter.statut
        form.populate_obj(inter)
        inter.technicien_id = form.technicien_id.data if form.technicien_id.data and form.technicien_id.data > 0 else None
        if form.statut.data == 'termine' and not inter.date_fin:
            inter.date_fin = datetime.utcnow()
            eq = Equipement.query.get(inter.equipement_id)
            if eq and eq.statut != 'operationnel':
                eq.statut = 'operationnel'
        if form.statut.data == 'en_cours' and not inter.date_debut:
            inter.date_debut = datetime.utcnow()
        db.session.commit()
        from app.services.audit_service import log_update
        if old_statut != inter.statut:
            log_update(current_user.id, 'intervention', inter.id, {'statut': f'{old_statut} -> {inter.statut}'})
        else:
            log_update(current_user.id, 'intervention', inter.id, {'titre': inter.titre})
        flash('Intervention modifiee avec succes', 'success')
        return redirect(url_for('interventions.liste'))
    if not form.technicien_id.data:
        form.technicien_id.data = 0
    return render_template('interventions/form.html', form=form, titre='Modifier intervention')

@interventions_bp.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    inter = Intervention.query.get_or_404(id)
    from app.services.audit_service import log_delete
    log_delete(current_user.id, 'intervention', id, {'titre': inter.titre})
    InterventionPiece.query.filter_by(intervention_id=id).delete()
    db.session.delete(inter)
    db.session.commit()
    flash('Intervention supprimee', 'success')
    return redirect(url_for('interventions.liste'))

@interventions_bp.route('/details/<int:id>')
@login_required
def details(id):
    inter = Intervention.query.options(db.joinedload(Intervention.equipement)).get_or_404(id)
    pieces = InterventionPiece.query.filter_by(intervention_id=id).all()
    return render_template('interventions/details.html', intervention=inter, pieces=pieces, PieceRechange=PieceRechange)

@interventions_bp.route('/ajouter-piece/<int:id>', methods=['POST'])
@login_required
def ajouter_piece(id):
    inter = Intervention.query.get_or_404(id)
    piece_id = request.form.get('piece_id', type=int)
    quantite = int(request.form.get('quantite', 1))
    if not piece_id:
        flash('Selectionnez une piece', 'danger')
        return redirect(url_for('interventions.details', id=id))
    quantite = max(1, quantite)
    piece = PieceRechange.query.get(piece_id)
    if not piece or not piece.actif:
        flash('Piece invalide', 'danger')
        return redirect(url_for('interventions.details', id=id))
    ip = InterventionPiece(intervention_id=id, piece_id=piece_id, quantite=quantite)
    db.session.add(ip)
    if piece.quantite_stock >= quantite:
        piece.quantite_stock -= quantite
        piece.date_derniere_sortie = datetime.utcnow()
        mv = MouvementStock(piece_id=piece_id, intervention_id=id, type_mouvement='sortie',
                           quantite=quantite, description=f'Utilise dans intervention: {inter.titre}')
        db.session.add(mv)
    else:
        flash(f'Stock insuffisant pour {piece.nom} (stock: {piece.quantite_stock})', 'warning')
    db.session.commit()
    flash('Piece ajoutee a l\'intervention', 'success')
    return redirect(url_for('interventions.details', id=id))

@interventions_bp.route('/termine/<int:id>')
@login_required
def terminer(id):
    inter = Intervention.query.get_or_404(id)
    inter.statut = 'termine'
    inter.date_fin = datetime.utcnow()
    if inter.date_debut and inter.duree is None:
        delta = (inter.date_fin - inter.date_debut).total_seconds() / 3600
        inter.duree = round(delta, 2)
    eq = Equipement.query.get(inter.equipement_id)
    if eq:
        eq.statut = 'operationnel'
    from app.services.audit_service import log_update
    log_update(current_user.id, 'intervention', id, {'action': 'terminer', 'duree': inter.duree})
    db.session.commit()
    flash('Intervention terminee', 'success')
    return redirect(url_for('interventions.liste'))
