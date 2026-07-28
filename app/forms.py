from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField, TextAreaField,
                    FloatField, IntegerField, DateField, BooleanField,
                    SubmitField, EmailField, FileField, SelectMultipleField)
from wtforms.validators import DataRequired, Email, Optional, NumberRange, Length

class LoginForm(FlaskForm):
    username = StringField('Nom d\'utilisateur', validators=[DataRequired()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])

class UserForm(FlaskForm):
    username = StringField('Nom d\'utilisateur', validators=[DataRequired(), Length(min=3, max=80)])
    email = EmailField('Email', validators=[DataRequired(), Email()])
    nom = StringField('Nom complet', validators=[DataRequired()])
    password = PasswordField('Mot de passe', validators=[Optional(), Length(min=6)])
    role = SelectField('Role', choices=[('admin', 'Administrateur'), ('responsable', 'Responsable Maintenance'), ('technicien', 'Technicien')])
    telephone = StringField('Telephone')
    actif = BooleanField('Actif')
    submit = SubmitField('Enregistrer')

class EquipementForm(FlaskForm):
    nom = StringField('Nom', validators=[DataRequired()])
    code = StringField('Code', validators=[DataRequired()])
    type = StringField('Type')
    marque = StringField('Marque')
    modele = StringField('Modele')
    numero_serie = StringField('Numero de serie')
    localisation = StringField('Localisation')
    date_installation = DateField('Date d\'installation', validators=[Optional()])
    statut = SelectField('Statut', choices=[
        ('operationnel', 'Operationnel'),
        ('en_panne', 'En panne'),
        ('maintenance', 'En maintenance'),
        ('hors_service', 'Hors service')
    ])
    description = TextAreaField('Description')
    fournisseur_id = SelectField('Fournisseur', coerce=int, validators=[Optional()])
    submit = SubmitField('Enregistrer')

class InterventionForm(FlaskForm):
    titre = StringField('Titre', validators=[DataRequired()])
    description = TextAreaField('Description')
    equipement_id = SelectField('Equipement', coerce=int, validators=[DataRequired()])
    technicien_id = SelectField('Technicien', coerce=int, validators=[Optional()])
    priorite = SelectField('Priorite', choices=[
        ('basse', 'Basse'), ('moyenne', 'Moyenne'),
        ('haute', 'Haute'), ('critique', 'Critique')
    ])
    statut = SelectField('Statut', choices=[
        ('planifiee', 'Planifiee'), ('en_cours', 'En cours'),
        ('termine', 'Terminee'), ('annulee', 'Annulee')
    ])
    type = SelectField('Type', choices=[('corrective', 'Corrective'), ('preventive', 'Preventive')])
    date_debut = DateField('Date debut', validators=[Optional()])
    date_fin = DateField('Date fin', validators=[Optional()])
    cout_main_oeuvre = FloatField('Cout main-d\'oeuvre', validators=[Optional()])
    cout_pieces = FloatField('Cout pieces', validators=[Optional()])
    duree = FloatField('Duree (heures)', validators=[Optional()])
    notes = TextAreaField('Notes')
    submit = SubmitField('Enregistrer')

class MaintenancesForm(FlaskForm):
    equipement_id = SelectField('Equipement', coerce=int, validators=[DataRequired()])
    titre = StringField('Titre', validators=[DataRequired()])
    description = TextAreaField('Description')
    type = SelectField('Type', choices=[
        ('inspection', 'Inspection'), ('nettoyage', 'Nettoyage'),
        ('lubrification', 'Lubrification'), ('calibration', 'Calibration'),
        ('remplacement', 'Remplacement piece'), ('generale', 'Revision generale')
    ])
    periode_jours = IntegerField('Periode (jours)', validators=[DataRequired(), NumberRange(min=1)])
    prochaine_date = DateField('Prochaine date', validators=[DataRequired()])
    actif = BooleanField('Actif', default=True)
    submit = SubmitField('Enregistrer')

class PanneForm(FlaskForm):
    equipement_id = SelectField('Equipement', coerce=int, validators=[DataRequired()])
    description = TextAreaField('Description de la panne', validators=[DataRequired()])
    cause = TextAreaField('Cause')
    gravite = SelectField('Gravite', choices=[
        ('faible', 'Faible'), ('moyenne', 'Moyenne'),
        ('grave', 'Grave'), ('critique', 'Critique')
    ])
    statut = SelectField('Statut', choices=[
        ('signalee', 'Signalee'), ('en_diagnostic', 'En diagnostic'),
        ('en_repair', 'En reparations'), ('resolue', 'Resolue')
    ])
    intervention_id = SelectField('Intervention liee', coerce=int, validators=[Optional()])
    submit = SubmitField('Enregistrer')

class PieceForm(FlaskForm):
    nom = StringField('Nom', validators=[DataRequired()])
    reference = StringField('Reference', validators=[DataRequired()])
    description = TextAreaField('Description')
    fournisseur_id = SelectField('Fournisseur', coerce=int, validators=[Optional()])
    prix_unitaire = FloatField('Prix unitaire', validators=[Optional()])
    quantite_stock = IntegerField('Quantite en stock', validators=[Optional()])
    seuil_alerte = IntegerField('Seuil d\'alerte', validators=[Optional(), NumberRange(min=0)])
    quantite_minimale = IntegerField('Quantite minimale', validators=[Optional(), NumberRange(min=0)])
    emplacement = StringField('Emplacement (rayon/casier)')
    categorie = StringField('Categorie')
    submit = SubmitField('Enregistrer')

class FournisseurForm(FlaskForm):
    nom = StringField('Nom', validators=[DataRequired()])
    contact = StringField('Contact')
    email = EmailField('Email')
    telephone = StringField('Telephone')
    adresse = TextAreaField('Adresse')
    site_web = StringField('Site web')
    submit = SubmitField('Enregistrer')

class RapportForm(FlaskForm):
    type_rapport = SelectField('Type de rapport', choices=[
        ('interventions', 'Interventions'),
        ('equipements', 'Equipements avec indicateurs'),
        ('pannes', 'Pannes'),
        ('pieces', 'Pieces et stocks'),
        ('cout', 'Couts de maintenance'),
        ('mtbf_mttr', 'MTBF/MTTR par equipement'),
        ('techniciens', 'Performance techniciens')
    ])
    date_debut = DateField('Date debut', validators=[DataRequired()])
    date_fin = DateField('Date fin', validators=[DataRequired()])
    format = SelectField('Format', choices=[('pdf', 'PDF'), ('excel', 'Excel')])
    submit = SubmitField('Generer le rapport')
