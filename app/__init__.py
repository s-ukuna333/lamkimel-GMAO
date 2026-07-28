from flask import Flask, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from datetime import datetime, timedelta
import os

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
mail = Mail()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address)

def create_app(config_name='development'):
    app = Flask(__name__)

    from app.config import config
    app.config.from_object(config.get(config_name, config['default']))

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Veuillez vous connecter pour acceder a cette page.'
    login_manager.refresh_view = 'auth.login'
    login_manager.needs_refresh_message = 'Session expiree. Veuillez vous reconnecter.'
    mail.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    @app.context_processor
    def inject_globals():
        return {
            'company_name': app.config.get('COMPANY_NAME', 'GMAO'),
            'current_year': datetime.utcnow().year
        }

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.equipements import equipements_bp
    from app.routes.interventions import interventions_bp
    from app.routes.maintenances import maintenances_bp
    from app.routes.pannes import pannes_bp
    from app.routes.pieces import pieces_bp
    from app.routes.techniciens import techniciens_bp
    from app.routes.fournisseurs import fournisseurs_bp
    from app.routes.rapports import rapports_bp
    from app.routes.notifications import notifications_bp
    from app.routes.utilisateurs import utilisateurs_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(equipements_bp)
    app.register_blueprint(interventions_bp)
    app.register_blueprint(maintenances_bp)
    app.register_blueprint(pannes_bp)
    app.register_blueprint(pieces_bp)
    app.register_blueprint(techniciens_bp)
    app.register_blueprint(fournisseurs_bp)
    app.register_blueprint(rapports_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(utilisateurs_bp)

    @app.route('/')
    def index():
        return redirect(url_for('dashboard.index'))

    @app.before_request
    def before_request():
        from flask_login import current_user
        if current_user.is_authenticated:
            from flask import session
            now = datetime.utcnow()
            if 'last_active' in session:
                last = session['last_active']
                if isinstance(last, str):
                    last = datetime.fromisoformat(last)
                timeout = app.config.get('SESSION_TIMEOUT', 3600)
                if (now - last).total_seconds() > timeout:
                    from flask_login import logout_user
                    logout_user()
                    session.clear()
                    from flask import flash, redirect, url_for
                    flash('Session expiree pour inactivite.', 'warning')
                    return redirect(url_for('auth.login'))
            session['last_active'] = now.isoformat()

    with app.app_context():
        db.create_all()
        from app.models import User
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', email='admin@gmao.com', password='admin123', role='admin', nom='Administrateur')
            db.session.add(admin)
            responsable = User(username='responsable', email='responsable@gmao.com', password='resp123', role='responsable', nom='Responsable Maintenance')
            db.session.add(responsable)
            technicien = User(username='technicien', email='technicien@gmao.com', password='tech123', role='technicien', nom='Technicien Principal')
            db.session.add(technicien)
            db.session.commit()

    return app
