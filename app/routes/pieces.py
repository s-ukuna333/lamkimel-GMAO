from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import PieceRechange, Fournisseur, MouvementStock, Intervention
from app.forms import PieceForm
from app.services.audit_service import log_create, log_update, log_delete
from datetime import datetime
import qrcode
import io
import base64

pieces_bp = Blueprint('pieces', __name__, url_prefix='/pieces')

@pieces_bp.route('/')
@login_required
def liste():
    alert = request.args.get('alert')
    query = PieceRechange.query.filter_by(actif=True)
    if alert:
        query = query.filter(PieceRechange.quantite_stock <= PieceRechange.seuil_alerte)
    pieces = query.order_by(PieceRechange.nom).all()
    return render_template('pieces/liste.html', pieces=pieces)

@pieces_bp.route('/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter():
    form = PieceForm()
    form.fournisseur_id.choices = [(0, 'Aucun')] + [(f.id, f.nom) for f in Fournisseur.query.filter_by(actif=True)]
    if form.validate_on_submit():
        p = PieceRechange(
            nom=form.nom.data, reference=form.reference.data, description=form.description.data,
            fournisseur_id=form.fournisseur_id.data if form.fournisseur_id.data and form.fournisseur_id.data > 0 else None,
            prix_unitaire=form.prix_unitaire.data or 0,
            quantite_stock=form.quantite_stock.data or 0,
            seuil_alerte=form.seuil_alerte.data or 5,
            emplacement=form.emplacement.data, categorie=form.categorie.data
        )
        p.code_barre = form.reference.data
        db.session.add(p)
        db.session.commit()
        log_create(current_user.id, 'piece', p.id, {'nom': p.nom, 'reference': p.reference})
        flash('Piece ajoutee avec succes', 'success')
        return redirect(url_for('pieces.liste'))
    return render_template('pieces/form.html', form=form, titre='Ajouter une piece')

@pieces_bp.route('/modifier/<int:id>', methods=['GET', 'POST'])
@login_required
def modifier(id):
    p = PieceRechange.query.get_or_404(id)
    form = PieceForm(obj=p)
    form.fournisseur_id.choices = [(0, 'Aucun')] + [(f.id, f.nom) for f in Fournisseur.query.filter_by(actif=True)]
    if form.validate_on_submit():
        form.populate_obj(p)
        p.fournisseur_id = form.fournisseur_id.data if form.fournisseur_id.data and form.fournisseur_id.data > 0 else None
        db.session.commit()
        log_update(current_user.id, 'piece', id, {'nom': p.nom})
        flash('Piece modifiee avec succes', 'success')
        return redirect(url_for('pieces.liste'))
    if not form.fournisseur_id.data:
        form.fournisseur_id.data = 0
    return render_template('pieces/form.html', form=form, titre='Modifier une piece')

@pieces_bp.route('/supprimer/<int:id>')
@login_required
def supprimer(id):
    p = PieceRechange.query.get_or_404(id)
    p.actif = False
    db.session.commit()
    log_delete(current_user.id, 'piece', id, {'nom': p.nom, 'reference': p.reference})
    flash('Piece supprimee', 'success')
    return redirect(url_for('pieces.liste'))

@pieces_bp.route('/stock/<int:id>', methods=['GET', 'POST'])
@login_required
def stock(id):
    p = PieceRechange.query.get_or_404(id)
    if request.method == 'POST':
        type_mvt = request.form.get('type_mouvement')
        quantite = max(1, int(request.form.get('quantite', 0)))
        description = request.form.get('description', '')
        if type_mvt == 'entree':
            p.quantite_stock += quantite
            p.date_derniere_entree = datetime.utcnow()
        elif type_mvt == 'sortie':
            if p.quantite_stock < quantite:
                flash(f'Stock insuffisant. Stock actuel: {p.quantite_stock}', 'danger')
                return redirect(url_for('pieces.stock', id=id))
            p.quantite_stock -= quantite
            p.date_derniere_sortie = datetime.utcnow()
        else:
            flash('Type de mouvement invalide', 'danger')
            return redirect(url_for('pieces.stock', id=id))
        mv = MouvementStock(piece_id=id, type_mouvement=type_mvt, quantite=quantite, description=description)
        db.session.add(mv)
        db.session.commit()
        log_create(current_user.id, 'mouvement_stock', None, {'piece': p.nom, 'type': type_mvt, 'quantite': quantite})
        flash('Mouvement enregistre', 'success')
        return redirect(url_for('pieces.liste'))
    page = request.args.get('page', 1, type=int)
    mouvements = MouvementStock.query.filter_by(piece_id=id).order_by(MouvementStock.date.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template('pieces/stock.html', piece=p, mouvements=mouvements.items, pagination=mouvements)

@pieces_bp.route('/mouvements')
@login_required
def mouvements():
    page = request.args.get('page', 1, type=int)
    mvt = MouvementStock.query.order_by(MouvementStock.date.desc()).paginate(page=page, per_page=30, error_out=False)
    return render_template('pieces/mouvements.html', mouvements=mvt.items, pagination=mvt)

@pieces_bp.route('/api/qrcode/<int:id>')
@login_required
def api_qrcode(id):
    p = PieceRechange.query.get_or_404(id)
    img = qrcode.make(f'GMAO:PIECE:{p.id}:{p.reference}')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return jsonify({'qr': base64.b64encode(buf.getvalue()).decode(), 'reference': p.reference, 'nom': p.nom})
