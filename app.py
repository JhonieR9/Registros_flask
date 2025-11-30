from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
import mysql.connector
import os
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'clave_super_secreta_formulario_2024'

# Configuración
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

ADMIN_PASSWORD = "admin123"

# Conexión MySQL
def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="Jhonier18.",
            database="formulario_db"
        )
        return connection
    except Exception as e:
        print(f"❌ Error de conexión a MySQL: {e}")
        return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def formulario():
    return render_template("formulario.html")


@app.route("/registrar", methods=["POST"])
def registrar():
    try:
        print("📝 Procesando formulario...")

        # Datos del formulario
        cedula = request.form.get("cedula", "").strip()
        nombre_completo = request.form.get("nombre_completo", "").strip()
        direccion = request.form.get("direccion", "").strip()
        ciudad = request.form.get("ciudad", "").strip()
        celular = request.form.get("celular", "").strip()
        correo = request.form.get("correo", "").strip()
        disponibilidad = request.form.get("disponibilidad", "")
        disponibilidad_dias = request.form.get("dias", "")
        recomendaciones = request.form.get("recomendaciones", "")

        # Checkbox
        acepta_terminos = 1 if request.form.get("terminos") == "aceptado" else 0
        permisos_ubicacion = 1 if request.form.get("ubicacion") == "permitido" else 0

        # Validaciones
        if not cedula or not nombre_completo or not celular or not correo:
            flash("❌ Complete todos los campos obligatorios", "error")
            return redirect(url_for("formulario"))

        if not cedula.isdigit():
            flash("❌ La cédula debe ser numérica", "error")
            return redirect(url_for("formulario"))

        if not celular.isdigit() or len(celular) != 10:
            flash("❌ El celular debe tener 10 números", "error")
            return redirect(url_for("formulario"))

        # Habilidades
        habilidades = request.form.getlist("habilidades")
        habilidades_filtradas = [h.strip() for h in habilidades if h.strip()]

        if not habilidades_filtradas:
            flash("❌ Ingrese al menos una habilidad", "error")
            return redirect(url_for("formulario"))

        habilidades_tipo = "varias" if len(habilidades_filtradas) > 1 else "una"
        habilidades_str = ", ".join(habilidades_filtradas)

        # Foto
        foto_filename = ""
        if 'foto' in request.files:
            file = request.files['foto']
            if file and file.filename != '' and allowed_file(file.filename):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                ext = secure_filename(file.filename).split('.')[-1]
                foto_filename = f"foto_{timestamp}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], foto_filename))

        # Antecedentes
        antecedentes_filename = ""
        if 'antecedentes' in request.files:
            file = request.files['antecedentes']
            if file and file.filename != '':
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                ext = secure_filename(file.filename).split('.')[-1]
                antecedentes_filename = f"antecedentes_{timestamp}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], antecedentes_filename))

        # DB
        db = get_db_connection()
        if db is None:
            flash("❌ Error de conexión con la base de datos", "error")
            return redirect(url_for('formulario'))

        cursor = db.cursor()

        sql = """
            INSERT INTO registro_personas
            (cedula, nombre_completo, direccion, ciudad, foto_identificacion,
             antecedentes, habilidades_tipo, tareas, celular, correo,
             acepta_terminos, permisos_ubicacion, disponibilidad,
             disponibilidad_dias, recomendaciones)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        valores = (
            cedula, nombre_completo, direccion, ciudad, foto_filename,
            antecedentes_filename, habilidades_tipo, habilidades_str,
            celular, correo, acepta_terminos, permisos_ubicacion,
            disponibilidad, disponibilidad_dias, recomendaciones
        )

        cursor.execute(sql, valores)
        db.commit()

        cursor.close()
        db.close()

        flash("✅ ¡Registro completado exitosamente!", "success")
        return redirect(url_for('formulario'))

    except mysql.connector.Error as err:
        flash(f"❌ Error de base de datos: {err}", "error")
        return redirect(url_for("formulario"))

    except Exception as e:
        flash(f"❌ Error inesperado: {e}", "error")
        return redirect(url_for("formulario"))


# -------------------- ADMIN --------------------

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if session.get('admin_logged_in'):
        return redirect(url_for('ver_registros'))

    if request.method == 'POST':
        password = request.form.get('password', '').strip()
        if password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash("✅ Acceso concedido", "success")
            return redirect(url_for('ver_registros'))
        else:
            flash("❌ Contraseña incorrecta", "error")

    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash("🔒 Sesión cerrada", "success")
    return redirect(url_for("formulario"))


@app.route('/registros')
def ver_registros():
    if not session.get('admin_logged_in'):
        flash("🔒 Debe iniciar sesión como administrador", "error")
        return redirect(url_for("admin_login"))

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM registro_personas
            ORDER BY fecha_registro DESC
        """)
        registros = cursor.fetchall()
        cursor.close()
        db.close()

        return render_template("registros.html", registros=registros)

    except Exception as e:
        flash(f"❌ Error al cargar registros: {e}", "error")
        return render_template("registros.html", registros=[])


@app.route('/descargar/<filename>')
def descargar_archivo(filename):
    if not session.get('admin_logged_in'):
        flash("🔒 Acceso denegado", "error")
        return redirect(url_for("admin_login"))

    try:
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)
    except:
        flash("❌ Archivo no encontrado", "error")
        return redirect(url_for("ver_registros"))


# ---------------- CREAR TABLA SI NO EXISTE ----------------

def crear_tabla_si_no_existe():
    try:
        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS registro_personas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                cedula VARCHAR(20) NOT NULL UNIQUE,
                nombre_completo VARCHAR(150) NOT NULL,
                direccion VARCHAR(100),
                ciudad VARCHAR(100),
                foto_identificacion VARCHAR(255),
                antecedentes VARCHAR(255),
                habilidades_tipo VARCHAR(20),
                tareas TEXT,
                celular VARCHAR(10) NOT NULL,
                correo VARCHAR(120) NOT NULL,
                acepta_terminos TINYINT(1),
                permisos_ubicacion TINYINT(1),
                disponibilidad VARCHAR(50),
                disponibilidad_dias VARCHAR(50),
                recomendaciones TEXT,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.commit()
        cursor.close()
        db.close()
        print("✅ Tabla verificada")

    except Exception as e:
        print("❌ Error creando tabla:", e)


if __name__ == "__main__":
    os.makedirs('static/uploads', exist_ok=True)
    crear_tabla_si_no_existe()

    app.run(debug=True, host='127.0.0.1', port=5000)
