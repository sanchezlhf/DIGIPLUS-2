from flask import Blueprint, render_template

digitalizacion_bp = Blueprint('digitalizacion_bp', __name__, template_folder='../templates/modulos')

@digitalizacion_bp.route('/digitalizacion')
def digitalizacion():
    return render_template('digitalizacion.html')
