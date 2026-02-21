import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import cloudinary
import cloudinary.uploader
from app.routes.login import login_bp  # Asegúrate de tener la ruta correcta para login
from dotenv import load_dotenv
from app.models.models import Usuario, Categoria, Documento  # Importa desde la carpeta models
from flask_migrate import Migrate  # Importar Flask-Migrate
from app.routes.almacenamiento import almacenamiento_bp  # Asegúrate de que la ruta sea correcta
from app.models import Documento  # Esto debería funcionar si tienes __init__.py en models/

# Cargar las variables de entorno desde el archivo .env
load_dotenv()

# Inicializa SQLAlchemy
db = SQLAlchemy()

def create_app():
    app = Flask(__name__, template_folder='app/templates')

    # Cargar la configuración desde config.py
    app.config.from_object('config.Config')

    # Configuración de Cloudinary
    cloudinary_url = os.getenv('CLOUDINARY_URL')
    if cloudinary_url:
        try:
            # Configuración de Cloudinary utilizando las variables de entorno
            cloudinary.config(
                cloud_name=cloudinary_url.split('@')[1].split(':')[0],
                api_key=cloudinary_url.split(':')[1].split('/')[0],
                api_secret=cloudinary_url.split(':')[2].split('@')[0]
            )
        except Exception as e:
            print(f"Error al configurar Cloudinary: {e}")
            raise ValueError("Configuración de Cloudinary incorrecta")
    else:
        raise ValueError("CLOUDINARY_URL no está configurado en .env")

    # Configura el secret key para Flask
    app.secret_key = os.urandom(24)  # Usando un secreto aleatorio

    # Registra el Blueprint para el login
    app.register_blueprint(login_bp, url_prefix='/login')
    
    app.register_blueprint(almacenamiento_bp, url_prefix='/almacenamiento')


    # Inicializa la base de datos
    db.init_app(app)

    # Inicializa Flask-Migrate
    migrate = Migrate(app, db)

    return app

# Crear la app
app = create_app()

# Crear las tablas en la base de datos al iniciar la aplicación
# Esto debe estar dentro del contexto de la aplicación
with app.app_context():
    db.create_all()  # Esto crea todas las tablas de los modelos definidos

# Arrancar la aplicación
if __name__ == '__main__':
    app.run(debug=True)
