import os
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
import cloudinary
import cloudinary.uploader
from werkzeug.utils import secure_filename
from app import db  # Asegúrate de importar la instancia de SQLAlchemy

# Modelos de la base de datos
from app.models import Documento  # Asegúrate de importar el modelo Documento

# Tipos de documentos permitidos (formatos)
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "doc", "docx", "xlsx", "txt"}

# Función para verificar si el archivo tiene una extensión permitida
def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

almacenamiento_bp = Blueprint("almacenamiento", __name__, url_prefix="/almacenamiento")

@almacenamiento_bp.get("/")
def view():
    # Obtener los últimos 10 documentos desde la base de datos
    docs = Documento.query.order_by(Documento.subido_en.desc()).limit(10).all()
    return render_template("almacenamiento.html", docs=docs)

@almacenamiento_bp.post("/upload")
def upload():
    f = request.files.get("file")
    if not f or f.filename == "":
        flash("No se recibió ningún archivo.", "danger")
        return redirect(url_for("almacenamiento.view"))

    if not allowed_file(f.filename):
        flash("Tipo de archivo no permitido.", "danger")
        return redirect(url_for("almacenamiento.view"))

    # Obtener los metadatos del archivo
    title = (request.form.get("titulo") or "").strip()
    created_date = (request.form.get("fecha_creacion") or "").strip()  # YYYY-MM-DD
    owner = (request.form.get("titular") or "").strip()
    category = (request.form.get("id_categoria") or "").strip()
    notes = (request.form.get("comentarios") or "").strip()

    if not title:
        flash("El nombre del documento es obligatorio.", "danger")
        return redirect(url_for("almacenamiento.view"))

    original_name = secure_filename(f.filename)
    mime_type = f.mimetype or ""

    # Cargar el documento a Cloudinary
    try:
        upload_result = cloudinary.uploader.upload(
            f,
            folder="digiplus/documentos",
            resource_type="auto",
            use_filename=True,
            unique_filename=True,
        )
    except Exception as e:
        flash(f"Error subiendo a Cloudinary: {e}", "danger")
        return redirect(url_for("almacenamiento.view"))

    # Obtener la información de Cloudinary
    public_id = upload_result.get("public_id")
    secure_url = upload_result.get("secure_url")
    url = upload_result.get("url") or secure_url
    size_bytes = upload_result.get("bytes")

    if not public_id or not secure_url:
        flash("Cloudinary no devolvió datos válidos (public_id / secure_url).", "danger")
        return redirect(url_for("almacenamiento.view"))

    # Guardar el documento en la base de datos
    new_doc = Documento(
        codigo="DOC-" + str(datetime.utcnow().timestamp()).replace(".", "")[:8],  # Generar código único
        titulo=title,
        fecha_creacion=created_date or None,
        titular=owner or None,
        comentarios=notes or None,
        id_categoria=category or None,
        id_usuario_subio=1,  # Asume que el usuario está logueado con id 1 o ajusta según tu implementación
        archivo_url=url,
        archivo_nombre=original_name,
        archivo_tipo=mime_type or None,
        archivo_size_bytes=size_bytes,
        version_actual=1,  # Primera versión
        tiene_versiones_previas=False,  # Sin versiones previas
        subido_en=datetime.utcnow()
    )

    # Agregar el nuevo documento a la base de datos
    db.session.add(new_doc)
    db.session.commit()

    flash("✅ Documento subido a Cloudinary y registrado en la base de datos.", "success")
    return redirect(url_for("almacenamiento.view"))
