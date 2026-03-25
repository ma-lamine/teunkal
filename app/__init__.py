from flask import Flask
from .extensions import db
from .config import Config


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    with app.app_context():
        from .models import Summary
        db.create_all()

        from .routes import main
        app.register_blueprint(main)

    return app
