from flask import Flask
from flask_login import LoginManager
from werkzeug.security import generate_password_hash
from app.models.database import db, User
from app.routes.auth import auth_bp
from app.routes.wp import wp_bp
from app.routes.ml import ml_bp


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "rahasia-spk-umkm-2026"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///spk_umkm.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    app.register_blueprint(auth_bp)
    app.register_blueprint(wp_bp)
    app.register_blueprint(ml_bp)

    with app.app_context():
        db.create_all()
        if User.query.count() == 0:
            akun_awal = [
                User(nama="Admin Sistem", username="admin", password_hash=generate_password_hash("admin123"), role="admin"),
                User(nama="Penilai UMKM", username="penilai", password_hash=generate_password_hash("penilai123"), role="penilai"),
                User(nama="Pimpinan UMKM", username="pimpinan", password_hash=generate_password_hash("pimpinan123"), role="pimpinan"),
            ]
            db.session.add_all(akun_awal)
            db.session.commit()

    return app
