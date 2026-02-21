import os
from dotenv import load_dotenv

# Cargar las variables de entorno desde un archivo .env
load_dotenv()

class Config:
    # Configuración de Cloudinary
    CLOUDINARY_URL = os.getenv('CLOUDINARY_URL', 'cloudinary://268966566931295:PVIs_dQ_jLW0l3zHSwMoU4Mr83U@dvbmsxz9t')

    # Configuración de la base de datos MySQL
    MYSQL_HOST = os.getenv('MYSQL_HOST', '127.0.0.1')
    MYSQL_PORT = os.getenv('MYSQL_PORT', '3307')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_DB = os.getenv('MYSQL_DB', 'digiplus_db')

    # URI para la conexión con la base de datos MySQL
    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False  # Desactivar el seguimiento de modificaciones
    SECRET_KEY = os.urandom(24)  # Genera un secreto aleatorio para las sesiones
