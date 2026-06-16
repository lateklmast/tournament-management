import os
from flask import Flask
from extensions import db


def create_app():
    app = Flask(__name__)

    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-change-me-in-prod')

    db_url = os.environ.get('DATABASE_URL', 'sqlite:///tournament.db')
    # Railway exports postgres:// but SQLAlchemy requires postgresql://
    if db_url.startswith('postgres://'):
        db_url = db_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    from routes.tournament import bp as t_bp
    from routes.stage import bp as s_bp
    from routes.match import bp as m_bp
    from routes.series import bp as sr_bp

    for bp in (t_bp, s_bp, m_bp, sr_bp):
        app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app
