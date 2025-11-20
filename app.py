from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.sessions import SessionMiddleware
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import sqlite3
import bcrypt
import re

app = FastAPI()

# Middleware de sesiones
app.add_middleware(SessionMiddleware, secret_key="SUPER_SECRETO_CAMBIAR")

# Archivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

mensajes_recibidos = []


# ===============================
#  VALIDACIÓN Y ENCRIPTACIÓN
# ===============================

def validar_password(password):
    patron = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[\W_]).{8,}$"
    return re.match(patron, password)

def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

def verificar_password(password, hashed):
    return bcrypt.checkpw(password.encode("utf-8"), hashed)


# ===============================
#  CONEXIÓN A BASE DE DATOS
# ===============================

def get_db_connection():
    conn = sqlite3.connect("canciones.db")
    conn.row_factory = sqlite3.Row
    return conn


# ===============================
#      CONTROL DE ROLES
# ===============================

def require_admin(request: Request):
    return request.session.get("rol") == "admin"


# ===============================
#            LOGIN
# ===============================

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login", response_class=HTMLResponse)
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM usuarios WHERE username=?", (username,)).fetchone()
    conn.close()

    if not user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "❌ Usuario o contraseña incorrecta"})

    if not verificar_password(password, user["password"]):
        return templates.TemplateResponse("login.html", {"request": request, "error": "❌ Usuario o contraseña incorrecta"})

    request.session["usuario"] = user["username"]
    request.session["rol"] = user["rol"]

    return RedirectResponse("/", status_code=302)

@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=302)


# ===============================
#            REGISTRO
# ===============================

@app.get("/registrar", response_class=HTMLResponse)
async def registrar_page(request: Request):
    if not require_admin(request):
        return RedirectResponse("/login")

    return templates.TemplateResponse("registrar.html", {"request": request})

@app.post("/registrar", response_class=HTMLResponse)
async def registrar(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    rol: str = Form(...)
):
    if not require_admin(request):
        return RedirectResponse("/login")

    if not validar_password(password):
        return templates.TemplateResponse("registrar.html", {
            "request": request,
            "error": "⚠️ La contraseña no cumple los requisitos de seguridad."
        })

    hashed = hash_password(password)

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("INSERT INTO usuarios (username, password, rol) VALUES (?, ?, ?)",
                       (username, hashed, rol))
        conn.commit()
    except:
        return templates.TemplateResponse("registrar.html", {
            "request": request,
            "error": "⚠️ El usuario ya existe."
        })

    conn.close()

    return templates.TemplateResponse("registrar.html", {
        "request": request,
        "mensaje": "Usuario creado exitosamente ✔"
    })


# ===============================
#            INICIO
# ===============================

@app.get("/", response_class=HTMLResponse)
async def hoja_vida(request: Request):
    return templates.TemplateResponse("hoja_vida.html", {
        "request": request,
        "usuario": request.session.get("usuario"),
        "rol": request.session.get("rol")
    })


# ===============================
#        CATÁLOGO DE MÚSICA
# ===============================

@app.get("/catalogo", response_class=HTMLResponse)
async def catalogo(request: Request):
    conn = get_db_connection()
    canciones = conn.execute("SELECT * FROM canciones").fetchall()
    conn.close()
    return templates.TemplateResponse("catalogo.html", {
        "request": request,
        "canciones": canciones,
        "usuario": request.session.get("usuario")
    })


# ===============================
#    AGREGAR CANCIÓN (ADMIN)
# ===============================

@app.get("/agregar", response_class=HTMLResponse)
async def agregar_page(request: Request):
    if not require_admin(request):
        return RedirectResponse("/login")
    return templates.TemplateResponse("agregar.html", {"request": request})

@app.post("/agregar", response_class=HTMLResponse)
async def agregar_cancion(
    request: Request,
    nombre: str = Form(...),
    descripcion: str = Form(...),
    imagen: str = Form(...),
    video: str = Form(...)
):
    if not require_admin(request):
        return RedirectResponse("/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO canciones (nombre, descripcion, imagen, video) VALUES (?, ?, ?, ?)",
        (nombre, descripcion, imagen, video)
    )
    conn.commit()
    conn.close()

    return templates.TemplateResponse("agregar.html", {
        "request": request,
        "mensaje": f"✅ Canción '{nombre}' agregada correctamente."
    })


# ===============================
#     PANEL ADMIN — DASHBOARD
# ===============================

@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    if not require_admin(request):
        return RedirectResponse("/login")

    conn = get_db_connection()
    canciones = conn.execute("SELECT * FROM canciones").fetchall()
    usuarios = conn.execute("SELECT * FROM usuarios").fetchall()
    conn.close()

    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "canciones": canciones,
        "usuarios": usuarios,
        "usuario": request.session.get("usuario")
    })


# ===============================
#    EDITAR CANCIÓN (ADMIN)
# ===============================

@app.get("/admin/editar/{id}", response_class=HTMLResponse)
async def admin_editar_cancion(request: Request, id: int):
    if not require_admin(request):
        return RedirectResponse("/login")

    conn = get_db_connection()
    cancion = conn.execute("SELECT * FROM canciones WHERE id=?", (id,)).fetchone()
    conn.close()

    return templates.TemplateResponse("admin_editar.html", {
        "request": request,
        "cancion": cancion
    })


@app.post("/admin/editar/{id}", response_class=HTMLResponse)
async def admin_editar_guardar(
    request: Request,
    id: int,
    nombre: str = Form(...),
    descripcion: str = Form(...),
    imagen: str = Form(...),
    video: str = Form(...)
):
    if not require_admin(request):
        return RedirectResponse("/login")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE canciones SET
        nombre = ?, descripcion = ?, imagen = ?, video = ?
        WHERE id = ?
    """, (nombre, descripcion, imagen, video, id))
    conn.commit()
    conn.close()

    return RedirectResponse("/admin", status_code=302)


# ===============================
#    ELIMINAR CANCIÓN (ADMIN)
# ===============================

@app.get("/admin/eliminar/{id}")
async def admin_eliminar_cancion(request: Request, id: int):
    if not require_admin(request):
        return RedirectResponse("/login")

    conn = get_db_connection()
    conn.execute("DELETE FROM canciones WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return RedirectResponse("/admin", status_code=302)


# ===============================
#           CONTACTO
# ===============================

@app.get("/contacto", response_class=HTMLResponse)
async def contacto_page(request: Request):
    return templates.TemplateResponse("contacto.html", {"request": request})

@app.post("/contacto", response_class=HTMLResponse)
async def enviar_contacto(
    request: Request,
    nombre: str = Form(...),
    correo: str = Form(...),
    mensaje: str = Form(...)
):
    mensajes_recibidos.append({
        "nombre": nombre,
        "correo": correo,
        "mensaje": mensaje
    })

    return templates.TemplateResponse(
        "contacto.html",
        {
            "request": request,
            "mensaje": "Gracias por contactarme, pronto te responderé."
        }
    )


# ===============================
#            MAPA
# ===============================

@app.get("/mapa")
async def ver_mapa(request: Request):
    return templates.TemplateResponse("mapa.html", {"request": request})


# ===============================
#  SECCIÓN INTELIGENTE — IA
# ===============================

@app.get("/seccion-inteligente")
async def seccion_inteligente(request: Request):
    conn = get_db_connection()
    canciones = conn.execute("SELECT * FROM canciones").fetchall()
    conn.close()
    return templates.TemplateResponse("inteligente.html", {"request": request, "canciones": canciones})

@app.post("/seccion-inteligente/recomendar")
async def recomendar(request: Request):
    form = await request.form()
    cancion_id = int(form["cancion_id"])

    conn = get_db_connection()
    canciones = conn.execute("SELECT * FROM canciones").fetchall()
    conn.close()

    seleccionada = next((c for c in canciones if c["id"] == cancion_id), None)

    if not seleccionada:
        return templates.TemplateResponse("inteligente.html", {
            "request": request,
            "canciones": canciones,
            "mensaje": "⚠️ Canción no encontrada"
        })

    descripciones = [c["descripcion"] for c in canciones]
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(descripciones)

    idx = [c["id"] for c in canciones].index(seleccionada["id"])
    sim = cosine_similarity(tfidf_matrix[idx], tfidf_matrix).flatten()

    sim[idx] = -1
    recomendada = canciones[sim.argmax()]

    return templates.TemplateResponse("inteligente.html", {
        "request": request,
        "canciones": canciones,
        "seleccionada": seleccionada,
        "recomendacion": recomendada
    })
