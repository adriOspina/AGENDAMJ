import os
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "clave_segura"

# ---------------- CONFIGURACIÓN DE SUBIDA ----------------
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# ------------------- CONEXIÓN -------------------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="bd_cosmeticos"
    )

# Credenciales para acceder
USUARIO = "ADMINISTRADOR"
CLAVE = "Conexion2000"

# ---------- DECORADOR PARA PROTEGER RUTAS ----------
def login_requerido(ruta_func):
    def wrapper(*args, **kwargs):
        if "usuario" not in session:
            flash("⚠️ Debes iniciar sesión")
            return redirect("/")
        return ruta_func(*args, **kwargs)
    wrapper.__name__ = ruta_func.__name__
    return wrapper


# ------------------- LOGIN -------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = request.form["usuario"]
        clave = request.form["clave"]

        if usuario == USUARIO and clave == CLAVE:
            session["usuario"] = usuario
            return redirect("/clientes")
        else:
            flash("❌ Usuario o contraseña incorrectos")

    return render_template("login.html")


# ------------------- LOGOUT -------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("👋 Sesión cerrada")
    return redirect("/")


# ------------------- RUTA CLIENTES -------------------
@app.route("/clientes")
@login_requerido
def clientes():
    db = get_connection()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT id, foto, nombre, marca_tinte, numero_tinte, color_tinte,
               volumen_oxigenta, descripcion, fecha_registro
        FROM clientes
    """)
    clientes = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template("clientes.html", clientes=clientes)




# ------------------- AGREGAR -------------------
@app.route("/agregar", methods=["GET", "POST"])
@login_requerido
def agregar():
    if request.method == "POST":
        nombre = request.form["nombre"]
        marca_tinte = request.form["marca_tinte"]
        numero_tinte = request.form["numero_tinte"]
        color_tinte = request.form["color_tinte"]
        volumen_oxigenta = request.form["volumen_oxigenta"]
        descripcion = request.form["descripcion"]

        foto = None
        if "imagen" in request.files:
            file = request.files["imagen"]
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                file.save(filepath)
                foto = filename

        db = get_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO clientes (foto, nombre, marca_tinte, numero_tinte, color_tinte, volumen_oxigenta, descripcion, fecha_registro)
            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        """, (foto, nombre, marca_tinte, numero_tinte, color_tinte, volumen_oxigenta, descripcion))
        db.commit()
        cursor.close()
        db.close()

        flash("✅ Cliente agregado correctamente")
        return redirect("/clientes")

    return render_template("agregar.html")


# ------------------- ELIMINAR CLIENTE -------------------
@app.route("/eliminar/<int:id>")
@login_requerido
def eliminar(id):
    db = get_connection()
    cursor = db.cursor()

    cursor.execute("SELECT foto FROM clientes WHERE id = %s", (id,))
    resultado = cursor.fetchone()

    if resultado and resultado[0]:
        foto = resultado[0]
        ruta_foto = os.path.join(app.config["UPLOAD_FOLDER"], foto)
        if os.path.exists(ruta_foto):
            os.remove(ruta_foto)

    cursor.execute("DELETE FROM clientes WHERE id = %s", (id,))
    db.commit()
    cursor.close()
    db.close()

    flash("✅ Cliente eliminado correctamente")
    return redirect("/clientes")


# ------------------- EDITAR CLIENTE -------------------
@app.route("/editar/<int:id>", methods=["GET", "POST"])
@login_requerido
def editar(id):
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM clientes WHERE id = %s", (id,))
    cliente = cursor.fetchone()

    if not cliente:
        cursor.close()
        db.close()
        flash("⚠️ Cliente no encontrado")
        return redirect("/clientes")

    if request.method == "POST":
        nombre = request.form["nombre"]
        marca_tinte = request.form["marca_tinte"]
        numero_tinte = request.form["numero_tinte"]
        color_tinte = request.form["color_tinte"]
        volumen_oxigenta = request.form["volumen_oxigenta"]
        descripcion = request.form["descripcion"]

        foto = cliente["foto"]

        if "imagen" in request.files:
            file = request.files["imagen"]
            if file and allowed_file(file.filename):

                if foto:
                    ruta_foto_anterior = os.path.join(app.config["UPLOAD_FOLDER"], foto)
                    if os.path.exists(ruta_foto_anterior):
                        os.remove(ruta_foto_anterior)

                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                file.save(filepath)
                foto = filename

        cursor.execute("""
            UPDATE clientes
            SET foto=%s, nombre=%s, marca_tinte=%s, numero_tinte=%s, color_tinte=%s, volumen_oxigenta=%s, descripcion=%s
            WHERE id=%s
        """, (foto, nombre, marca_tinte, numero_tinte, color_tinte, volumen_oxigenta, descripcion, id))

        db.commit()
        cursor.close()
        db.close()

        flash("✅ Cliente actualizado correctamente")
        return redirect("/clientes")

    cursor.close()
    db.close()
    return render_template("editar.html", cliente=cliente)


# ------------------- MAIN -------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
