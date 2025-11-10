from flask import Flask, render_template, request, redirect, url_for, flash, session
from pymongo import MongoClient
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os

# ---------------- CONFIGURACIÓN BASE ----------------
app = Flask(__name__)
app.secret_key = "clave_super_segura"

# Conexión a MongoDB Atlas - usa la tuya (ya la tienes configurada)
MONGO_URI = os.environ.get("MONGO_URI", "mongodb+srv://admin123:admin123@tiendaloc.zxbgfrb.mongodb.net/")
client = MongoClient(MONGO_URI)
db = client["tiendaloc"]
productos = db.productos
usuarios = db.usuarios

# Configuración de subida de imágenes
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = { "png", "jpg", "jpeg", "gif" }

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

CATEGORIAS = ["Líquidos", "Frituras", "Lácteos", "Limpieza"]

# ---------------- LOGIN Y REGISTRO ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        correo = request.form["correo"]
        password = generate_password_hash(request.form["password"])
        if usuarios.find_one({"correo": correo}):
            flash("⚠️ Este correo ya está registrado.", "warning")
        else:
            usuarios.insert_one({"correo": correo, "password": password})
            flash("✅ Registro exitoso. Inicia sesión.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        correo = request.form["correo"]
        password = request.form["password"]
        user = usuarios.find_one({"correo": correo})
        if user and check_password_hash(user["password"], password):
            session["usuario"] = correo
            flash("Inicio de sesión exitoso.", "success")
            return redirect(url_for("index"))
        else:
            flash("❌ Correo o contraseña incorrectos.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("usuario", None)
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("login"))

# ---------------- FUNCIONES PRINCIPALES ----------------
@app.route("/")
def index():
    if "usuario" not in session:
        return redirect(url_for("login"))
    items = list(productos.find())
    conteo = {cat: productos.count_documents({"categoria": cat}) for cat in CATEGORIAS}
    return render_template("index.html", items=items, conteo=conteo)


@app.route("/create", methods=["GET", "POST"])
def create():
    if "usuario" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        nombre = request.form["nombre"]
        precio = float(request.form.get("precio", 0) or 0)
        cantidad = int(request.form.get("cantidad", 0) or 0)
        proveedor = request.form.get("proveedor")
        descripcion = request.form.get("descripcion")
        categoria = request.form.get("categoria")
        imagen = None
        if "imagen" in request.files:
            file = request.files["imagen"]
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                file.save(path)
                imagen = filename
        productos.insert_one({
            "nombre": nombre,
            "precio": precio,
            "cantidad": cantidad,
            "proveedor": proveedor,
            "descripcion": descripcion,
            "categoria": categoria,
            "imagen": imagen
        })
        flash("✅ Producto agregado correctamente.", "success")
        return redirect(url_for("index"))
    return render_template("create.html", categorias=CATEGORIAS)


@app.route("/edit/<id>", methods=["GET", "POST"])
def edit(id):
    if "usuario" not in session:
        return redirect(url_for("login"))
    producto = productos.find_one({"_id": ObjectId(id)})
    if request.method == "POST":
        nombre = request.form["nombre"]
        precio = float(request.form.get("precio", 0) or 0)
        cantidad = int(request.form.get("cantidad", 0) or 0)
        proveedor = request.form.get("proveedor")
        descripcion = request.form.get("descripcion")
        categoria = request.form.get("categoria")
        update_data = {
            "nombre": nombre,
            "precio": precio,
            "cantidad": cantidad,
            "proveedor": proveedor,
            "descripcion": descripcion,
            "categoria": categoria
        }
        if "imagen" in request.files:
            file = request.files["imagen"]
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                file.save(path)
                update_data["imagen"] = filename
        productos.update_one({"_id": ObjectId(id)}, {"$set": update_data})
        flash("✅ Producto actualizado correctamente.", "info")
        return redirect(url_for("index"))
    return render_template("edit.html", producto=producto, categorias=CATEGORIAS)


@app.route("/delete/<id>", methods=["POST"])
def delete(id):
    if "usuario" not in session:
        return redirect(url_for("login"))
    productos.delete_one({"_id": ObjectId(id)})
    flash("🗑️ Producto eliminado.", "danger")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
