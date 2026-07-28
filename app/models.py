import json
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True, index=True)
    action = db.Column(db.String(50), nullable=False)
    resource_type = db.Column(db.String(50), nullable=False)
    resource_id = db.Column(db.String(50), nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(50), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='audit_logs', lazy=True)

    def get_details_dict(self):
        if self.details:
            try:
                return json.loads(self.details)
            except (json.JSONDecodeError, TypeError):
                return {'raw': self.details}
        return {}

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    nom = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='technicien')
    telephone = db.Column(db.String(20))
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    notifications = db.relationship('Notification', backref='user', lazy=True)
    interventions = db.relationship('Intervention', backref='technicien_user', lazy=True, foreign_keys='Intervention.technicien_id')

    @property
    def password(self):
        raise AttributeError('password is not readable')

    @password.setter
    def password(self, pwd):
        self.password_hash = generate_password_hash(pwd)

    def verify_password(self, pwd):
        return check_password_hash(self.password_hash, pwd)

    def is_admin(self):
        return self.role == 'admin'

    def is_responsable(self):
        return self.role == 'responsable'

    def is_technicien(self):
        return self.role == 'technicien'

    def peut_gerer_utilisateurs(self):
        return self.role in ['admin']

    def __repr__(self):
        return f'<User {self.username}>'

class Fournisseur(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(100))
    email = db.Column(db.String(120))
    telephone = db.Column(db.String(20))
    adresse = db.Column(db.Text)
    site_web = db.Column(db.String(200))
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    equipements = db.relationship('Equipement', backref='fournisseur', lazy=True)
    pieces = db.relationship('PieceRechange', backref='fournisseur', lazy=True)

    def __repr__(self):
        return f'<Fournisseur {self.nom}>'

class Equipement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(50), unique=True, nullable=False)
    type = db.Column(db.String(50))
    marque = db.Column(db.String(50))
    modele = db.Column(db.String(50))
    numero_serie = db.Column(db.String(100))
    localisation = db.Column(db.String(100))
    date_installation = db.Column(db.Date)
    statut = db.Column(db.String(20), default='operationnel')
    description = db.Column(db.Text)
    fournisseur_id = db.Column(db.Integer, db.ForeignKey('fournisseur.id'), index=True)
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    interventions = db.relationship('Intervention', backref='equipement', lazy='dynamic')
    maintenances = db.relationship('MaintenancePreventive', backref='equipement', lazy='dynamic')
    pannes = db.relationship('Panne', backref='equipement', lazy='dynamic')
    documents = db.relationship('Document', backref='equipement', lazy=True)

    def temps_arret_total(self):
        total = sum((i.duree or 0) for i in self.interventions if i.statut == 'termine' and i.type == 'corrective')
        return total

    def nb_pannes(self):
        return sum(1 for i in self.interventions if i.type == 'corrective' and i.statut == 'termine')

    def mtbf(self):
        pannes = self.nb_pannes()
        if pannes == 0:
            return 0
        total_uptime = 0
        if self.interventions:
            first = min((i.date_creation for i in self.interventions if i.date_creation), default=datetime.utcnow())
            last = max((i.date_fin for i in self.interventions if i.date_fin), default=datetime.utcnow())
            total_seconds = (last - first).total_seconds() if last > first else 0
            total_uptime = total_seconds / 3600
        return round(total_uptime / pannes, 2) if pannes > 0 else 0

    def mttr(self):
        interventions = [i for i in self.interventions if i.type == 'corrective' and i.statut == 'termine' and i.duree]
        if not interventions:
            return 0
        total_duree = sum(i.duree for i in interventions)
        return round(total_duree / len(interventions), 2)

    def disponibilite(self):
        total = sum((i.duree or 0) for i in self.interventions if i.statut == 'termine')
        if total == 0:
            return 100.0
        uptime = max(0, 8760 - total)
        return round((uptime / 8760) * 100, 2)

    def __repr__(self):
        return f'<Equipement {self.nom}>'

class Intervention(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    equipement_id = db.Column(db.Integer, db.ForeignKey('equipement.id'), nullable=False, index=True)
    technicien_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    priorite = db.Column(db.String(20), default='moyenne')
    statut = db.Column(db.String(20), default='planifiee')
    type = db.Column(db.String(20), default='corrective')
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    date_debut = db.Column(db.DateTime)
    date_fin = db.Column(db.DateTime)
    cout_main_oeuvre = db.Column(db.Numeric(10, 2), default=0)
    cout_pieces = db.Column(db.Numeric(10, 2), default=0)
    duree = db.Column(db.Float)
    notes = db.Column(db.Text)
    rapport = db.Column(db.Text)

    pieces_utilisees = db.relationship('InterventionPiece', backref='intervention', lazy=True)
    pannes = db.relationship('Panne', backref='intervention', lazy=True)

    @property
    def cout_total(self):
        return (self.cout_main_oeuvre or 0) + (self.cout_pieces or 0)

    @property
    def priorite_classe(self):
        classes = {'basse': 'success', 'moyenne': 'warning', 'haute': 'danger', 'critique': 'dark'}
        return classes.get(self.priorite, 'secondary')

    @property
    def statut_classe(self):
        classes = {'planifiee': 'secondary', 'en_cours': 'primary', 'termine': 'success', 'annulee': 'danger'}
        return classes.get(self.statut, 'secondary')

class InterventionPiece(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    intervention_id = db.Column(db.Integer, db.ForeignKey('intervention.id'), nullable=False, index=True)
    piece_id = db.Column(db.Integer, db.ForeignKey('piece_rechange.id'), nullable=False, index=True)
    quantite = db.Column(db.Integer, default=1)

    piece = db.relationship('PieceRechange', backref='intervention_pieces')

class MaintenancePreventive(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equipement_id = db.Column(db.Integer, db.ForeignKey('equipement.id'), nullable=False, index=True)
    titre = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    type = db.Column(db.String(50))
    periode_jours = db.Column(db.Integer, nullable=False)
    prochaine_date = db.Column(db.Date, nullable=False)
    derniere_execution = db.Column(db.Date)
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    def est_en_retard(self):
        return self.actif and self.prochaine_date < datetime.utcnow().date()

    def jours_restant(self):
        return (self.prochaine_date - datetime.utcnow().date()).days

class Panne(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equipement_id = db.Column(db.Integer, db.ForeignKey('equipement.id'), nullable=False, index=True)
    intervention_id = db.Column(db.Integer, db.ForeignKey('intervention.id'), index=True)
    date_signalement = db.Column(db.DateTime, default=datetime.utcnow)
    date_resolution = db.Column(db.DateTime)
    description = db.Column(db.Text, nullable=False)
    cause = db.Column(db.Text)
    gravite = db.Column(db.String(20), default='moyenne')
    statut = db.Column(db.String(20), default='signalee')

class PieceRechange(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    reference = db.Column(db.String(50), unique=True, nullable=False)
    code_barre = db.Column(db.String(100), unique=True, nullable=True)
    qr_code = db.Column(db.Text, nullable=True)
    description = db.Column(db.Text)
    fournisseur_id = db.Column(db.Integer, db.ForeignKey('fournisseur.id'), index=True)
    prix_unitaire = db.Column(db.Numeric(10, 2), default=0)
    quantite_stock = db.Column(db.Integer, default=0)
    quantite_minimale = db.Column(db.Integer, default=0)
    seuil_alerte = db.Column(db.Integer, default=5)
    emplacement = db.Column(db.String(100))
    categorie = db.Column(db.String(50))
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    date_derniere_entree = db.Column(db.DateTime, nullable=True)
    date_derniere_sortie = db.Column(db.DateTime, nullable=True)

    def est_bas(self):
        return self.quantite_stock <= self.seuil_alerte

    def est_critique(self):
        return self.quantite_stock <= self.quantite_minimale

    def valeur_stock(self):
        return self.quantite_stock * self.prix_unitaire

class MouvementStock(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    piece_id = db.Column(db.Integer, db.ForeignKey('piece_rechange.id'), nullable=False, index=True)
    intervention_id = db.Column(db.Integer, db.ForeignKey('intervention.id'), index=True)
    type_mouvement = db.Column(db.String(20), nullable=False)
    quantite = db.Column(db.Integer, nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)

    piece = db.relationship('PieceRechange', backref='mouvements')

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    utilisateur_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(20), default='info')
    lu = db.Column(db.Boolean, default=False)
    lien = db.Column(db.String(200))
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

class CoutMaintenance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equipement_id = db.Column(db.Integer, db.ForeignKey('equipement.id'), index=True)
    intervention_id = db.Column(db.Integer, db.ForeignKey('intervention.id'), index=True)
    type_cout = db.Column(db.String(50))
    montant = db.Column(db.Numeric(10, 2), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equipement_id = db.Column(db.Integer, db.ForeignKey('equipement.id'), nullable=True, index=True)
    intervention_id = db.Column(db.Integer, db.ForeignKey('intervention.id'), nullable=True, index=True)
    nom = db.Column(db.String(200), nullable=False)
    type_fichier = db.Column(db.String(50))
    fichier = db.Column(db.String(500))
    taille = db.Column(db.Integer, default=0)
    date_upload = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)

class CalendarEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    date_debut = db.Column(db.DateTime, nullable=False)
    date_fin = db.Column(db.DateTime, nullable=True)
    type = db.Column(db.String(50), default='maintenance')
    couleur = db.Column(db.String(7), default='#0d6efd')
    intervention_id = db.Column(db.Integer, db.ForeignKey('intervention.id'), nullable=True, index=True)
    maintenance_id = db.Column(db.Integer, db.ForeignKey('maintenance_preventive.id'), nullable=True, index=True)
    utilisateur_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    statut = db.Column(db.String(20), default='planifie')
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
