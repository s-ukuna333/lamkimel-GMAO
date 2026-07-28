from datetime import datetime, timedelta
from app import db
from app.models import Notification, PieceRechange, MaintenancePreventive, Equipement, Intervention

def check_stock_alerts():
    pieces = PieceRechange.query.filter(
        PieceRechange.actif == True,
        PieceRechange.quantite_stock <= PieceRechange.seuil_alerte
    ).all()
    for p in pieces:
        existing = Notification.query.filter(
            Notification.message.contains(f'Stock bas: {p.nom}'),
            Notification.lu == False
        ).first()
        if not existing:
            notif = Notification(
                message=f'Stock bas: {p.nom} (ref: {p.reference}) - Stock: {p.quantite_stock}/{p.seuil_alerte}',
                type='warning',
                lien='/pieces/'
            )
            db.session.add(notif)

def check_maintenance_alerts():
    maintenances = MaintenancePreventive.query.filter(
        MaintenancePreventive.actif == True,
        MaintenancePreventive.prochaine_date <= datetime.utcnow().date() + timedelta(days=7)
    ).all()
    for m in maintenances:
        jours = (m.prochaine_date - datetime.utcnow().date()).days
        if jours < 0:
            msg = f'Maintenance en retard: {m.titre} ({m.equipement.nom if m.equipement else "N/A"})'
        elif jours == 0:
            msg = f'Maintenance aujourd-hui: {m.titre} ({m.equipement.nom if m.equipement else "N/A"})'
        else:
            msg = f'Maintenance dans {jours} jours: {m.titre} ({m.equipement.nom if m.equipement else "N/A"})'
        
        existing = Notification.query.filter(
            Notification.message.contains(f'{m.titre}'),
            Notification.lu == False,
            Notification.date_creation >= datetime.utcnow() - timedelta(days=1)
        ).first()
        if not existing:
            notif = Notification(
                message=msg,
                type='info',
                lien='/maintenances/'
            )
            db.session.add(notif)

def check_equipment_status():
    pannes = Equipement.query.filter_by(statut='en_panne', actif=True).all()
    for eq in pannes:
        existing = Notification.query.filter(
            Notification.message.contains(f'Equipement en panne: {eq.nom}'),
            Notification.lu == False
        ).first()
        if not existing:
            notif = Notification(
                message=f'Equipement en panne: {eq.nom} ({eq.code})',
                type='danger',
                lien=f'/equipements/details/{eq.id}'
            )
            db.session.add(notif)

def check_critical_interventions():
    interventions = Intervention.query.filter_by(priorite='critique', statut='planifiee').all()
    for i in interventions:
        existing = Notification.query.filter(
            Notification.message.contains(f'Intervention critique: {i.titre}'),
            Notification.lu == False
        ).first()
        if not existing:
            notif = Notification(
                message=f'Intervention critique: {i.titre} ({i.equipement.nom if i.equipement else "N/A"})',
                type='danger',
                lien=f'/interventions/details/{i.id}'
            )
            db.session.add(notif)

def run_all_checks():
    check_stock_alerts()
    check_maintenance_alerts()
    check_equipment_status()
    check_critical_interventions()
    db.session.commit()
