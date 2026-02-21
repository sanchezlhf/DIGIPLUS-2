from flask import Blueprint, render_template, request, redirect, url_for, flash

login_bp = Blueprint('login_bp', __name__)

@login_bp.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        contrasena = request.form.get('contrasena')

        # Validación simple (falta aún configurar acceso por tipos de usuario)
        if usuario == 'admin' and contrasena == '1234':
            return redirect(url_for('login_bp.pagina_principal'))
        else:
            flash('Credenciales incorrectas', 'danger')
            return redirect(url_for('login_bp.login'))

    return render_template('modulos/login.html')

# Página principal (conjunto de módulos)
@login_bp.route('/inicio')
def pagina_principal():
    return render_template('modulos/pagina_principal.html')

@login_bp.route('/reportes_generar', methods=['POST'])
def reportes_generar():
    # Lógica de generación de reportes
    return redirect(url_for('login_bp.reportes'))


# módulo digitalización
@login_bp.route('/digitalizacion')
def digitalizacion():
    return render_template('modulos/digitalizacion.html')

@login_bp.route('/almacenamiento')
def almacenamiento():
    # Obtener el parámetro 'highlight' de la URL
    highlight = (request.args.get("highlight") or "").strip()
    highlight_doc = None

    try:
        # Obtener todos los documentos desde la base de datos
        docs = Documento.query.all()
    except Exception as e:
        flash(f"Error al obtener los documentos: {e}", "danger")
        docs = []  # En caso de error, asignar una lista vacía a 'docs'

    # Si se pasa el parámetro 'highlight', resaltar un documento específico
    if highlight:
        highlight_doc = Documento.query.filter_by(codigo=highlight).first()  # Buscar el documento por su código

    # Retornar la plantilla 'almacenamiento.html' con los documentos y el documento resaltado si se encontró
    return render_template('modulos/almacenamiento.html', docs=docs, highlight_doc=highlight_doc)



# módulo trazabilidad
@login_bp.route('/trazabilidad')
def trazabilidad():
    return render_template('modulos/trazabilidad.html')

# módulo reportes
@login_bp.route('/reportes')
def reportes():
    return render_template('modulos/reportes.html')


#  AÑADIDO: SUBIDA A CLOUDINARY (SIN BD POR AHORA)

import os
from flask import Blueprint, render_template, request, redirect, url_for, flash
import cloudinary
import cloudinary.uploader
from werkzeug.utils import secure_filename
from datetime import datetime
from app import db
from app.models.models import Documento  
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "doc", "docx", "xlsx", "txt"}

# Función para verificar si el archivo tiene una extensión permitida
def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# Función para generar códigos tipo DOC-0001, DOC-0002, ...
def next_doc_code() -> str:
    """
    Genera códigos tipo DOC-0001, DOC-0002... (sin BD: se basa en DOCUMENTS_MEMORY)
    """
    max_n = 0
    return f"DOC-{max_n + 1:04d}"

almacenamiento_bp = Blueprint("almacenamiento", __name__, url_prefix="/almacenamiento")

# Ruta para ver los documentos
@almacenamiento_bp.get("/")
def view():
    # Obtener los últimos 10 documentos desde la base de datos
    docs = Documento.query.order_by(Documento.uploaded_at.desc()).limit(10).all()
    return render_template("modulos/almacenamiento.html", docs=docs)

# Ruta para subir documentos
@almacenamiento_bp.route("/upload", methods=["POST"])
def upload():
    f = request.files.get("file")
    if not f or f.filename == "":
        flash("No se recibió ningún archivo.", "danger")
        return redirect(url_for("almacenamiento.view"))

    if not allowed_file(f.filename):
        flash("Tipo de archivo no permitido.", "danger")
        return redirect(url_for("almacenamiento.view"))

    # Obtener los metadatos del archivo
    title = (request.form.get("title") or "").strip()
    created_date = (request.form.get("created_date") or "").strip()  # YYYY-MM-DD
    owner = (request.form.get("owner") or "").strip()
    category = (request.form.get("category") or "").strip()
    notes = (request.form.get("notes") or "").strip()

    if not title:
        flash("El nombre del documento es obligatorio.", "danger")
        return redirect(url_for("almacenamiento.view"))

    # Limpiar el nombre del archivo
    original_name = secure_filename(f.filename)
    mime_type = f.mimetype or ""

    # Subir el archivo a Cloudinary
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

    # Registrar también en trazabilidad (catálogo + evento inicial)
    doc_code = next_doc_code()

    # Registrar el documento en la base de datos
    new_doc = Documento(
        codigo=doc_code,  # Genera código único para el documento
        titulo=title,
        fecha_creacion=created_date or None,
        titular=owner or None,
        comentarios=notes or None,
        id_categoria=category or None,
        archivo_nombre=original_name,
        archivo_url=url,
        archivo_tipo=f.mimetype,
        archivo_size_bytes=size_bytes,
        version_actual="v1",
        tiene_versiones_previas=False,
        subido_en=datetime.utcnow()
    )

    # Guardar el nuevo documento en la base de datos
    db.session.add(new_doc)
    db.session.commit()

    # Registrar también en trazabilidad (catálogo + evento inicial)
    TRAZA_DOCUMENTOS.append({
        "code": doc_code,
        "title": title,
        "original_filename": original_name,
        "created_date": created_date or None,
        "owner": owner or None,
        "category": category or None,
        "notes": notes or None,
        "has_previous_versions": False,
        "versions": ["v1"],
        "url": secure_url,
    })

    if doc_code not in TRAZA_EVENTOS:
        TRAZA_EVENTOS[doc_code] = []

    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    TRAZA_EVENTOS[doc_code].append({
        "ts": now,
        "event": "Carga manual",
        "detail": "Documento subido al módulo de almacenamiento y registrado en Cloudinary",
    })
    TRAZA_EVENTOS[doc_code].append({
        "ts": now,
        "event": "Ubicación actual",
        "detail": "Cloudinary / digiplus/documentos",
    })

    flash("✅ Documento subido a Cloudinary, registrado en la base de datos y trazabilidad.", "success")
    return redirect(url_for("almacenamiento.view"))



# TRAZABILIDAD

TRAZA_DOCUMENTOS = [
    {
        "code": "DOC-0001",
        "title": "Contrato Servicio",
        "original_filename": "contrato_servicio.pdf",
        "created_date": "2026-01-10",
        "owner": "Juan Pérez",
        "category": "Legal",
        "notes": "Contrato inicial",
        "has_previous_versions": True,
        "versions": ["v1", "v2"],
        "url": "https://example.com/doc1.pdf"
    },
    {
        "code": "DOC-0002",
        "title": "Factura Enero",
        "original_filename": "factura_enero.pdf",
        "created_date": "2026-01-15",
        "owner": "Empresa X",
        "category": "Facturas",
        "notes": "Pago 30 días",
        "has_previous_versions": False,
        "versions": ["v1"],
        "url": "https://example.com/doc2.pdf"
    }
]

TRAZA_EVENTOS = {
    "DOC-0001": [
        {"ts": "2026-01-10 09:10", "event": "Digitalización", "detail": "Documento digitalizado desde escáner"},
        {"ts": "2026-01-11 14:33", "event": "Modificación", "detail": "Se corrigió el nombre del titular"},
        {"ts": "2026-01-12 18:02", "event": "Ubicación actual", "detail": "Archivo en nube (Cloudinary) / carpeta Legal"},
    ],
    "DOC-0002": [
        {"ts": "2026-01-15 10:00", "event": "Carga manual", "detail": "Documento subido por usuario"},
        {"ts": "2026-01-15 10:02", "event": "Ubicación actual", "detail": "Archivo en nube (Cloudinary) / carpeta Facturas"},
    ],
}


@login_bp.route('/trazabilidad/buscar', methods=['GET'])
def trazabilidad_buscar():
    q_title = (request.args.get("title") or "").strip().lower()
    q_owner = (request.args.get("owner") or "").strip().lower()
    q_category = (request.args.get("category") or "").strip().lower()
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()

    def in_date_range(d):
        cd = d.get("created_date") or ""
        if date_from and cd and cd < date_from:
            return False
        if date_to and cd and cd > date_to:
            return False
        return True

    docs = []
    for d in TRAZA_DOCUMENTOS:
        blob = (d.get("title", "") + " " + d.get("original_filename", "")).lower()
        if q_title and q_title not in blob:
            continue
        if q_owner and q_owner not in (d.get("owner", "").lower()):
            continue
        if q_category and q_category not in (d.get("category", "").lower()):
            continue
        if not in_date_range(d):
            continue
        docs.append(d)

    return render_template('modulos/trazabilidad.html', docs=docs, selected_doc=None, timeline=None, detail_doc=None)


@login_bp.route('/trazabilidad/timeline', methods=['GET'])
def trazabilidad_timeline():
    mode = (request.args.get("mode") or "code").strip()
    value = (request.args.get("value") or "").strip()

    if not value:
        flash("Ingresa un código o nombre para consultar trazabilidad.", "warning")
        return render_template('modulos/trazabilidad.html', docs=None, selected_doc=None, timeline=None, detail_doc=None)

    selected_doc = None
    if mode == "code":
        selected_doc = next((d for d in TRAZA_DOCUMENTOS if d.get("code") == value), None)
    else:
        v = value.lower()
        selected_doc = next((d for d in TRAZA_DOCUMENTOS if v in d.get("title", "").lower()), None)

    if not selected_doc:
        flash("No se encontró el documento.", "danger")
        return render_template('modulos/trazabilidad.html', docs=None, selected_doc=None, timeline=None, detail_doc=None)

    timeline = TRAZA_EVENTOS.get(selected_doc["code"], [])
    return render_template('modulos/trazabilidad.html', docs=None, selected_doc=selected_doc, timeline=timeline, detail_doc=None)


@login_bp.route('/trazabilidad/detalle', methods=['GET'])
def trazabilidad_detalle():
    code = (request.args.get("code") or "").strip()

    if not code:
        flash("Falta el código del documento.", "warning")
        return render_template('modulos/trazabilidad.html', docs=None, selected_doc=None, timeline=None, detail_doc=None)

    detail_doc = next((d for d in TRAZA_DOCUMENTOS if d.get("code") == code), None)

    if not detail_doc:
        flash("No se encontró el documento.", "danger")
        return render_template('modulos/trazabilidad.html', docs=None, selected_doc=None, timeline=None, detail_doc=None)

    return render_template('modulos/trazabilidad.html', docs=None, selected_doc=None, timeline=None, detail_doc=detail_doc)


from io import BytesIO
from datetime import timedelta, datetime
from flask import send_file, render_template, flash, request
from openpyxl import Workbook
from collections import Counter

# Intento usar psutil si está instalado (opcional)
try:
    import psutil  # pip install psutil
except Exception:
    psutil = None

APP_STARTED_AT = datetime.utcnow()
REQUEST_LOG = []  # {ts, ip, path}
ERROR_LOG = []    # {ts, path, error_type, message}

@login_bp.before_app_request
def _track_requests():
    try:
        REQUEST_LOG.append({
            "ts": datetime.utcnow(),
            "ip": (request.headers.get("X-Forwarded-For") or request.remote_addr or "unknown").split(",")[0].strip(),
            "path": request.path
        })
        if len(REQUEST_LOG) > 20000:
            del REQUEST_LOG[:5000]
    except Exception:
        pass

@login_bp.teardown_app_request
def _track_errors(exc):
    if exc is None:
        return
    try:
        ERROR_LOG.append({
            "ts": datetime.utcnow(),
            "path": request.path,
            "error_type": type(exc).__name__,
            "message": str(exc)[:500]
        })
        if len(ERROR_LOG) > 5000:
            del ERROR_LOG[:1000]
    except Exception:
        pass

def _parse_date(s: str):
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None

def _in_range(date_str_or_dt, d_from, d_to):
    if date_str_or_dt is None:
        return False

    dt = None
    if isinstance(date_str_or_dt, datetime):
        dt = date_str_or_dt
    elif isinstance(date_str_or_dt, str):
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                dt = datetime.strptime(date_str_or_dt, fmt)
                break
            except Exception:
                continue

    if dt is None:
        return False

    d = dt.date()
    if d_from and d < d_from:
        return False
    if d_to and d > d_to:
        return False
    return True

def _system_metrics_snapshot():
    if psutil is None:
        return {"ram_used_mb": None, "ram_total_mb": None, "process_count": None}

    try:
        vm = psutil.virtual_memory()
        ram_used_mb = round((vm.total - vm.available) / (1024 * 1024), 1)
        ram_total_mb = round(vm.total / (1024 * 1024), 1)
        process_count = len(psutil.pids())
        return {"ram_used_mb": ram_used_mb, "ram_total_mb": ram_total_mb, "process_count": process_count}
    except Exception:
        return {"ram_used_mb": None, "ram_total_mb": None, "process_count": None}

def _estimate_concurrent_users(d_from, d_to, window_minutes=5):
    entries = [r for r in REQUEST_LOG if _in_range(r["ts"], d_from, d_to)]
    if not entries:
        return {"avg": 0, "peak": 0, "samples": 0}

    entries.sort(key=lambda x: x["ts"])
    window = timedelta(minutes=window_minutes)
    step = timedelta(minutes=1)

    left = 0
    right = 0
    n = len(entries)

    cur = entries[0]["ts"]
    end = entries[-1]["ts"]

    samples = 0
    total = 0
    peak = 0

    while cur <= end:
        start = cur - window
        while left < n and entries[left]["ts"] < start:
            left += 1
        while right < n and entries[right]["ts"] <= cur:
            right += 1

        ips = {entries[k]["ip"] for k in range(left, right)}
        c = len(ips)
        total += c
        peak = max(peak, c)
        samples += 1
        cur += step

    avg = round(total / samples, 2) if samples else 0
    return {"avg": avg, "peak": peak, "samples": samples}

def _report_performance(d_from, d_to):
    # Calcular el tiempo de ejecución de la app
    uptime_sec = int((datetime.utcnow() - APP_STARTED_AT).total_seconds())
    
    # Obtener las solicitudes dentro del rango de fechas
    reqs = [r for r in REQUEST_LOG if _in_range(r["ts"], d_from, d_to)]
    
    # Estimación de usuarios concurrentes
    conc = _estimate_concurrent_users(d_from, d_to, window_minutes=5)
    
    # Obtener el estado del sistema (memoria y procesos)
    sysm = _system_metrics_snapshot()

    # Si se usa base de datos para documentos, se consulta desde la base
    docs_count = Documento.query.count()  # Reemplaza DOCUMENTS_MEMORY por una consulta a la base de datos
    cloud_docs = docs_count 

    return {
        "summary": {
            "app_started_at": APP_STARTED_AT.strftime("%Y-%m-%d %H:%M:%S"),
            "uptime_seconds": uptime_sec,
            "requests_in_range": len(reqs),
            "avg_concurrent_users": conc["avg"],
            "peak_concurrent_users": conc["peak"],
            "ram_used_mb": sysm["ram_used_mb"] if sysm["ram_used_mb"] is not None else "N/D",
            "ram_total_mb": sysm["ram_total_mb"] if sysm["ram_total_mb"] is not None else "N/D",
            "process_count": sysm["process_count"] if sysm["process_count"] is not None else "N/D",
            "docs_in_memory": docs_count,  # Actualizado para usar la base de datos
            "cloud_docs_est": cloud_docs,  # Actualizado para usar los documentos de Cloudinary
            "db_storage_mb": "N/D (sin BD)"
        },
        "rows": [
            {"metric": "Requests en rango", "value": len(reqs)},
            {"metric": "Usuarios simultáneos (promedio, ventana 5 min)", "value": conc["avg"]},
            {"metric": "Usuarios simultáneos (pico, ventana 5 min)", "value": conc["peak"]},
            {"metric": "RAM usada (MB)", "value": sysm["ram_used_mb"] if sysm["ram_used_mb"] is not None else "N/D"},
            {"metric": "RAM total (MB)", "value": sysm["ram_total_mb"] if sysm["ram_total_mb"] is not None else "N/D"},
            {"metric": "Procesos en el sistema", "value": sysm["process_count"] if sysm["process_count"] is not None else "N/D"},
            {"metric": "Documentos cargados (memoria)", "value": docs_count},  # Actualizado para usar la base de datos
            {"metric": "Almacenamiento BD (MB)", "value": "N/D (sin BD)"}
        ]
    }


def _build_excel(report_type: str, payload: dict):
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte"

    def write_kv(title, kv: dict, start_row=1):
        ws.cell(row=start_row, column=1, value=title)
        r = start_row + 1
        for k, v in kv.items():
            ws.cell(row=r, column=1, value=str(k))
            ws.cell(row=r, column=2, value=str(v))
            r += 1
        return r + 1

    row = 1
    row = write_kv(f"Reporte: {report_type}", payload.get("summary", {}), start_row=row)

    if report_type == "performance":
        ws.cell(row=row, column=1, value="Métricas")
        row += 1
        ws.cell(row=row, column=1, value="Métrica")
        ws.cell(row=row, column=2, value="Valor")
        row += 1
        for it in payload.get("rows", []):
            ws.cell(row=row, column=1, value=it.get("metric"))
            ws.cell(row=row, column=2, value=str(it.get("value")))
            row += 1

    elif report_type == "digitalizaciones":
        ws.cell(row=row, column=1, value="Documentos subidos (detalle)")
        row += 1
        headers = ["Código", "Categoría", "Título", "Fecha de subida"]
        for c, h in enumerate(headers, start=1):
            ws.cell(row=row, column=c, value=h)
        row += 1
        for it in payload.get("rows", []):
            ws.cell(row=row, column=1, value=it.get("code"))
            ws.cell(row=row, column=2, value=it.get("category"))
            ws.cell(row=row, column=3, value=it.get("title"))
            ws.cell(row=row, column=4, value=it.get("uploaded_at"))
            row += 1

    elif report_type == "errores":
        ws.cell(row=row, column=1, value="Errores capturados")
        row += 1
        headers = ["Fecha/Hora", "Ruta", "Tipo", "Mensaje"]
        for c, h in enumerate(headers, start=1):
            ws.cell(row=row, column=c, value=h)
        row += 1
        for it in payload.get("rows", []):
            ws.cell(row=row, column=1, value=it.get("ts"))
            ws.cell(row=row, column=2, value=it.get("path"))
            ws.cell(row=row, column=3, value=it.get("type"))
            ws.cell(row=row, column=4, value=it.get("message"))
            row += 1

    elif report_type == "anomalias":
        ws.cell(row=row, column=1, value="Duplicados")
        row += 1
        headers = ["Código", "Título", "Motivo"]
        for c, h in enumerate(headers, start=1):
            ws.cell(row=row, column=c, value=h)
        row += 1
        for it in payload.get("duplicates", []):
            ws.cell(row=row, column=1, value=it.get("code"))
            ws.cell(row=row, column=2, value=it.get("title"))
            ws.cell(row=row, column=3, value=it.get("reason"))
            row += 1

        row += 2
        ws.cell(row=row, column=1, value="Entregas atrasadas")
        row += 1
        headers = ["Código", "Título", "Fecha creación", "Fecha subida", "Días atraso"]
        for c, h in enumerate(headers, start=1):
            ws.cell(row=row, column=c, value=h)
        row += 1
        for it in payload.get("delayed", []):
            ws.cell(row=row, column=1, value=it.get("code"))
            ws.cell(row=row, column=2, value=it.get("title"))
            ws.cell(row=row, column=3, value=it.get("created_date"))
            ws.cell(row=row, column=4, value=it.get("uploaded_at"))
            ws.cell(row=row, column=5, value=it.get("delay_days"))
            row += 1

        row += 2
        ws.cell(row=row, column=1, value="Pérdida de documentos")
        row += 1
        headers = ["Código", "Motivo"]
        for c, h in enumerate(headers, start=1):
            ws.cell(row=row, column=c, value=h)
        row += 1
        for it in payload.get("lost", []):
            ws.cell(row=row, column=1, value=it.get("code"))
            ws.cell(row=row, column=2, value=it.get("reason"))
            row += 1

    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream

