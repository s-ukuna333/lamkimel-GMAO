from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import (Equipement, Intervention, Panne, PieceRechange,
                        MaintenancePreventive, User, Fournisseur, MouvementStock)
from datetime import datetime, timedelta
from sqlalchemy import func, extract, case

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

def dashboard_stats():
    now = datetime.utcnow()

    # --- Equipment stats (1 grouped query) ---
    eq_rows = db.session.query(
        Equipement.statut,
        func.count(Equipement.id)
    ).filter_by(actif=True).group_by(Equipement.statut).all()
    eq_map = dict(eq_rows)
    total_equipements = sum(eq_map.values())
    equipements_operationnels = eq_map.get('operationnel', 0)
    equipements_panne = eq_map.get('en_panne', 0)
    equipements_maintenance = eq_map.get('maintenance', 0)
    equipements_hors_service = eq_map.get('hors_service', 0)

    # --- Intervention stats (1 grouped query) ---
    int_rows = db.session.query(
        Intervention.statut,
        func.count(Intervention.id)
    ).group_by(Intervention.statut).all()
    int_map = dict(int_rows)
    total_interventions = sum(int_map.values())
    interventions_encours = int_map.get('en_cours', 0)
    interventions_terminees = int_map.get('termine', 0)
    interventions_planifiees = int_map.get('planifiee', 0)

    # --- Intervention types (1 grouped query) ---
    type_rows = db.session.query(
        Intervention.type,
        func.count(Intervention.id)
    ).group_by(Intervention.type).all()
    type_map = dict(type_rows)
    intervention_types = {
        'corrective': type_map.get('corrective', 0),
        'preventive': type_map.get('preventive', 0)
    }

    # --- Panne stats (1 grouped query) ---
    panne_resolue = db.session.query(
        func.count(Panne.id)
    ).filter(Panne.statut == 'resolue').scalar() or 0
    pannes_resolues = panne_resolue
    pannes_non_resolues = Panne.query.count() - panne_resolue

    # --- Piece stock alerts ---
    pieces_bas = PieceRechange.query.filter(
        PieceRechange.quantite_stock <= PieceRechange.seuil_alerte,
        PieceRechange.actif == True
    ).count()
    pieces_critiques = PieceRechange.query.filter(
        PieceRechange.quantite_stock <= PieceRechange.quantite_minimale,
        PieceRechange.actif == True
    ).count()

    # --- Maintenance alerts ---
    today = now.date()
    maintenances_retard = MaintenancePreventive.query.filter(
        MaintenancePreventive.actif == True,
        MaintenancePreventive.prochaine_date < today
    ).count()
    maintenances_a_venir = MaintenancePreventive.query.filter(
        MaintenancePreventive.actif == True,
        MaintenancePreventive.prochaine_date.between(
            today, today + timedelta(days=30)
        )
    ).count()

    techniciens_actifs = User.query.filter_by(actif=True, role='technicien').count()
    fournisseurs_actifs = Fournisseur.query.filter_by(actif=True).count()
    valeur_stock = db.session.query(
        func.sum(PieceRechange.quantite_stock * PieceRechange.prix_unitaire)
    ).filter_by(actif=True).scalar() or 0

    # --- Optimized MTBF / MTTR / Disponibilité (aggregate queries, no N+1) ---
    total_eq = max(total_equipements, 1)

    # MTTR: avg repair time for completed corrective interventions
    mttr_row = db.session.query(
        func.avg(Intervention.duree)
    ).filter(
        Intervention.type == 'corrective',
        Intervention.statut == 'termine',
        Intervention.duree.isnot(None)
    ).scalar()
    mttr_total = round(mttr_row, 2) if mttr_row else 0

    # Total downtime (hours) for completed interventions
    total_downtime = db.session.query(
        func.sum(func.coalesce(Intervention.duree, 0))
    ).filter(Intervention.statut == 'termine').scalar() or 0

    # Estimation simple disponibilité = max(0, (8760 - downtime/eq) / 8760) * 100
    avg_downtime = total_downtime / total_eq
    dispo_total = round(max(0, (8760 - avg_downtime) / 8760 * 100), 2)

    # MTBF: total calendar hours across all equipment / total corrective interventions
    total_pannes = type_map.get('corrective', 0)
    if total_pannes:
        per_eq = total_pannes / total_eq
        mtbf_total = round(8760 / per_eq, 2) if per_eq else 0
    else:
        mtbf_total = 0

    # --- Cost aggregates ---
    cout_total = db.session.query(
        func.sum(func.coalesce(Intervention.cout_main_oeuvre, 0) + func.coalesce(Intervention.cout_pieces, 0))
    ).filter(Intervention.statut == 'termine').scalar() or 0

    cout_mois = db.session.query(
        func.sum(func.coalesce(Intervention.cout_main_oeuvre, 0) + func.coalesce(Intervention.cout_pieces, 0))
    ).filter(
        Intervention.statut == 'termine',
        extract('month', Intervention.date_fin) == now.month,
        extract('year', Intervention.date_fin) == now.year
    ).scalar() or 0

    # --- Recent items ---
    dernieres_interventions = Intervention.query.options(
        db.joinedload(Intervention.equipement)
    ).order_by(Intervention.date_creation.desc()).limit(5).all()

    prochaines_maintenances = MaintenancePreventive.query.options(
        db.joinedload(MaintenancePreventive.equipement)
    ).filter(
        MaintenancePreventive.actif == True
    ).order_by(MaintenancePreventive.prochaine_date.asc()).limit(5).all()

    # --- Monthly chart data (2 queries instead of 12) ---
    six_months_ago = now - timedelta(days=180)

    month_counts = dict(db.session.query(
        extract('year', Intervention.date_creation),
        extract('month', Intervention.date_creation),
        func.count(Intervention.id)
    ).filter(
        Intervention.date_creation >= six_months_ago
    ).group_by(
        extract('year', Intervention.date_creation),
        extract('month', Intervention.date_creation)
    ).all())

    month_costs = dict(db.session.query(
        extract('year', Intervention.date_fin),
        extract('month', Intervention.date_fin),
        func.sum(func.coalesce(Intervention.cout_main_oeuvre, 0) + func.coalesce(Intervention.cout_pieces, 0))
    ).filter(
        Intervention.statut == 'termine',
        Intervention.date_fin >= six_months_ago
    ).group_by(
        extract('year', Intervention.date_fin),
        extract('month', Intervention.date_fin)
    ).all())

    mois_labels = []
    mois_data = []
    mois_cout_data = []
    for i in range(5, -1, -1):
        d = now - timedelta(days=30 * i)
        mois_labels.append(d.strftime('%b %Y'))
        key = (d.year, d.month)
        mois_data.append(month_counts.get(key, 0))
        mois_cout_data.append(round(float(month_costs.get(key, 0)), 2))

    # --- Top equipment (already optimized — single grouped query) ---
    top_equipements = db.session.query(
        Equipement.nom, Equipement.code,
        func.count(Intervention.id).label('total')
    ).join(Intervention).filter(
        Intervention.date_creation >= now - timedelta(days=365)
    ).group_by(Equipement.id).order_by(func.count(Intervention.id).desc()).limit(5).all()

    stats_equipements = {
        'operationnel': equipements_operationnels,
        'en_panne': equipements_panne,
        'maintenance': equipements_maintenance,
        'hors_service': equipements_hors_service
    }

    return {
        'total_equipements': total_equipements,
        'equipements_operationnels': equipements_operationnels,
        'equipements_panne': equipements_panne,
        'equipements_maintenance': equipements_maintenance,
        'total_interventions': total_interventions,
        'interventions_encours': interventions_encours,
        'interventions_terminees': interventions_terminees,
        'interventions_planifiees': interventions_planifiees,
        'pannes_non_resolues': pannes_non_resolues,
        'pannes_resolues': pannes_resolues,
        'pieces_bas': pieces_bas,
        'pieces_critiques': pieces_critiques,
        'maintenances_retard': maintenances_retard,
        'maintenances_a_venir': maintenances_a_venir,
        'techniciens_actifs': techniciens_actifs,
        'fournisseurs_actifs': fournisseurs_actifs,
        'valeur_stock': round(valeur_stock, 2),
        'mtbf_total': round(mtbf_total, 2),
        'mttr_total': round(mttr_total, 2),
        'dispo_total': round(dispo_total, 2),
        'cout_total': round(cout_total, 2),
        'cout_mois': round(cout_mois, 2),
        'dernieres_interventions': dernieres_interventions,
        'prochaines_maintenances': prochaines_maintenances,
        'stats_equipements': stats_equipements,
        'mois_labels': mois_labels,
        'mois_data': mois_data,
        'mois_cout_data': mois_cout_data,
        'intervention_types': intervention_types,
        'top_equipements': top_equipements,
        'current_user': current_user
    }

@dashboard_bp.route('/')
@login_required
def index():
    ctx = dashboard_stats()
    return render_template('dashboard.html', **ctx)

@dashboard_bp.route('/api/stats')
@login_required
def api_stats():
    return jsonify(dashboard_stats())
