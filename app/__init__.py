from flask import Flask
from flask_sqlalchemy import SQLAlchemy

# Instancia de la base de datos
db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # Configurar el secret key
    app.secret_key = '1'

    # Cargar la configuración desde config.py
    app.config.from_object('config.Config')  # Asegúrate de tener la configuración de la base de datos aquí

    # Inicializar la base de datos
    db.init_app(app)

    # Registrar blueprints
    from app.routes.login import login_bp
    app.register_blueprint(login_bp)

    from app.routes.digitalizacion import digitalizacion_bp
    app.register_blueprint(digitalizacion_bp)

    # Otros blueprints que puedas tener
    # ...

    return app
