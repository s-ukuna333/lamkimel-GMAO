# GMAO Pro - Application de Gestion de Maintenance

Application web moderne de GMAO (Computerized Maintenance Management System) deployee avec Flask.

## Fonctionnalites

### Modules principaux
- **Tableau de bord** - KPIs en temps reel (MTBF, MTTR, Disponibilite, couts)
- **Equipements** - Gestion complete avec historique et indicateurs
- **Interventions** - Ordres de travail, suivi des couts et pieces
- **Maintenance preventive** - Planification et execution automatique
- **Pannes** - Signalement, diagnostic et resolution
- **Pieces & stocks** - Gestion des stocks avec alertes et codes-barres
- **Fournisseurs** - Gestion des fournisseurs et achats
- **Techniciens** - Suivi des performances
- **Rapports** - PDF, Excel, CSV avec filtres avances
- **Notifications** - Alertes automatiques (stock bas, MP en retard, pannes)
- **Utilisateurs** - 3 roles (Admin, Responsable, Technicien)

### Securite
- Audit log de toutes les actions (create/update/delete)
- Rate limiting sur le login
- Protection CSRF sur tous les formulaires
- Session timeout automatique
- Hachage des mots de passes (Werkzeug)
- Validation des entrees utilisateur
- Role-Based Access Control (RBAC)

## Installation

```bash
# Cloner le projet
cd gmao

# Installer les dependances
pip install -r requirements.txt

# Configurer l'environnement (optionnel)
cp .env.example .env
# Editer .env selon vos besoins

# Lancer l'application
python run.py
```

Acces: http://localhost:5000

## Comptes demo

| Utilisateur | Mot de passe | Role |
|------------|-------------|------|
| admin | admin123 | Administrateur |
| responsable | resp123 | Responsable |
| technicien | tech123 | Technicien |

## Structure du projet

```
gmao/
├── run.py                    # Point d'entree
├── requirements.txt          # Dependances Python
├── .env                      # Configuration environnement
├── .env.example              # Exemple de configuration
├── app/
│   ├── __init__.py          # Usine Flask
│   ├── config.py            # Configuration
│   ├── models.py            # Modeles SQLAlchemy
│   ├── forms.py             # Formulaires WTForms
│   ├── decorators.py        # Decorateurs (rate_limit, admin_required)
│   ├── services/            # Couche service
│   │   ├── audit_service.py    # Journalisation des actions
│   │   └── notification_service.py  # Notifications automatiques
│   ├── routes/              # Routes par module
│   ├── templates/           # Templates Jinja2
│   └── static/              # Fichiers statiques (CSS, JS)
└── instance/
    └── gmao.db              # Base de donnees SQLite
```

## Technologies

- **Backend**: Flask, SQLAlchemy, Flask-Login, Flask-WTF
- **Frontend**: Bootstrap 5, Chart.js, DataTables, FullCalendar
- **Base de donnees**: SQLite (dev), PostgreSQL (prod)
- **Rapports**: openpyxl (Excel), fpdf2 (PDF)
- **Securite**: Werkzeug, Flask-WTF CSRF

## API

### Notifications (AJAX)
- `GET /notifications/non-lues` - Notifications non lues (JSON)
- `GET /notifications/marquer-lu/<id>` - Marquer comme lu
- `GET /notifications/marquer-tout-lu` - Tout marquer

### QR Code
- `GET /pieces/api/qrcode/<id>` - Generer QR code piece (JSON)

### Statistiques
- `GET /dashboard/api/stats` - Statistiques tableau de bord (JSON)
