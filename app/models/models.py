from app import db  # Importa la instancia de db
from datetime import datetime


# Modelo para la tabla 'usuarios'
class Usuario(db.Model):
    __tablename__ = 'usuarios'

    id_usuario = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(100), nullable=False, unique=True)
    contrasena_hash = db.Column(db.String(200), nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    rol = db.Column(db.String(50), nullable=False)
    activo = db.Column(db.Boolean, default=True)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    # Relación con la tabla 'documentos'
    documentos_subidos = db.relationship('Documento', backref='usuario_subido', lazy='dynamic')

    def __repr__(self):
        return f'<Usuario {self.nombre}>'


# Modelo para la tabla 'categorias'
class Categoria(db.Model):
    __tablename__ = 'categorias'

    id_categoria = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.String(200), nullable=True)
    activo = db.Column(db.Boolean, default=True)

    # Relación con la tabla 'documentos'
    documentos_en_categoria = db.relationship('Documento', backref='categoria_documento', lazy='dynamic')

    def __repr__(self):
        return f'<Categoria {self.nombre}>'


# Modelo para la tabla 'documentos'
class Documento(db.Model):
    __tablename__ = 'documentos'

    id_documento = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(50), unique=True, nullable=False)
    titulo = db.Column(db.String(200))
    fecha_creacion = db.Column(db.Date)
    titular = db.Column(db.String(100))
    comentarios = db.Column(db.Text)
    nombre_archivo = db.Column(db.String(200))
    mime_type = db.Column(db.String(50))
    tamano_bytes = db.Column(db.BigInteger)
    cloud_url = db.Column(db.String(500))
    subido_en = db.Column(db.DateTime, default=datetime.utcnow)

    # Relación con la tabla 'categorias' y 'usuarios'
    id_categoria = db.Column(db.Integer, db.ForeignKey('categorias.id_categoria'))
    id_usuario_subio = db.Column(db.Integer, db.ForeignKey('usuarios.id_usuario'))

    # Relación con Reporte
    id_reporte = db.Column(db.Integer, db.ForeignKey('reportes.id_reporte'))  # Clave foránea para Reporte
    categoria = db.relationship('Categoria', backref='documentos_categoria', lazy='joined')
    usuario = db.relationship('Usuario', backref='documentos_subidos_usuarios', lazy='joined')
    reporte = db.relationship('Reporte', backref=db.backref('documentos_registrados', cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<Documento {self.titulo}>'


# Modelo para la tabla 'reportes'
class Reporte(db.Model):
    __tablename__ = 'reportes'

    id_reporte = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(50))
    fecha_desde = db.Column(db.Date)
    fecha_hasta = db.Column(db.Date)
    generado_en = db.Column(db.DateTime, default=datetime.utcnow)

    # Relación con la tabla 'documentos'
    documentos_registrados = db.relationship('Documento', backref='reporte', lazy='dynamic')  # Relación con Documento

    def __repr__(self):
        return f'<Reporte {self.tipo}>'


# Modelo para la tabla 'trazabilidad_evento'
class TrazabilidadEvento(db.Model):
    __tablename__ = 'trazabilidad_eventos'

    id_evento = db.Column(db.Integer, primary_key=True)
    tipo_evento = db.Column(db.String(50))
    detalle = db.Column(db.Text)
    fecha_evento = db.Column(db.DateTime)

    def __repr__(self):
        return f'<TrazabilidadEvento {self.tipo_evento}>'


# Modelo para la tabla 'reportedetalle'
class ReporteDetalle(db.Model):
    __tablename__ = 'reportes_detalle'

    id_detalle = db.Column(db.Integer, primary_key=True)
    id_reporte = db.Column(db.Integer, db.ForeignKey('reportes.id_reporte'))
    tipo_fila = db.Column(db.String(50))
    col_1 = db.Column(db.String(100))
    col_2 = db.Column(db.String(100))
    col_3 = db.Column(db.String(100))
    col_4 = db.Column(db.String(100))
    col_5 = db.Column(db.String(100))

    # Relación con la tabla 'reportes'
    reporte = db.relationship('Reporte', backref='detalle_reporte', lazy='joined')

    def __repr__(self):
        return f'<ReporteDetalle {self.id_detalle}>'