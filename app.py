"""
Fingerprint Art -- Interfaz web (Etapa 3)
=============================================

Aplicación web local que envuelve el motor ya validado (Fases 1-4)
en una interfaz de arrastrar-y-generar. Se corre en tu propia
computadora; no depende de ningún servidor externo.

Cómo correrla:
    pip install -r requirements.txt
    python app.py

Luego abre http://localhost:5050 en tu navegador.
"""

import os
import uuid
import numpy as np
from flask import Flask, request, render_template, send_from_directory, abort

from prototipo_motor import cargar_imagen, dividir_en_celdas, aplicar_modo_color
from motor_v2_huellas import cargar_huella
from motor_v3_flujo import (
    calcular_campo_orientacion,
    construir_matriz_angulos,
    generar_preview_con_flujo,
    generar_pdf_con_flujo,
)
from generar_guia_produccion import generar_guia_completa

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
HUELLA_DEFAULT = os.path.join(BASE_DIR, "huellas", "huella_base_espiral.png")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

EXTENSIONES_VALIDAS = {".jpg", ".jpeg", ".png"}

# Mensajes de error: se pasan como código i18n + texto de respaldo en español
# (por si el JavaScript no llegara a cargar). El selector de idioma del
# navegador los traduce del lado del cliente.
ERRORES = {
    "err_no_file": "Sube una fotografía para continuar.",
    "err_bad_format": "Formato no soportado. Usa JPG o PNG.",
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/generar", methods=["POST"])
def generar():
    archivo = request.files.get("foto")
    if not archivo or archivo.filename == "":
        return render_template("index.html", error="err_no_file", error_msg=ERRORES["err_no_file"])

    ext = os.path.splitext(archivo.filename)[1].lower()
    if ext not in EXTENSIONES_VALIDAS:
        return render_template("index.html", error="err_bad_format", error_msg=ERRORES["err_bad_format"])

    modo = request.form.get("modo", "color")
    grid = int(request.form.get("grid", 45))
    tonos = int(request.form.get("tonos", 12))
    tamano_mm = float(request.form.get("tamano_mm", 250))
    rotacion = request.form.get("rotacion", "flujo")

    grid = max(15, min(grid, 90))  # límites razonables para no colgar el navegador
    tonos = max(2, min(tonos, 24))

    job_id = uuid.uuid4().hex[:10]
    ruta_imagen = os.path.join(UPLOAD_DIR, f"{job_id}{ext}")
    archivo.save(ruta_imagen)

    img = cargar_imagen(ruta_imagen)
    huella = cargar_huella(HUELLA_DEFAULT)

    matriz = dividir_en_celdas(img, grid)
    matriz_final = aplicar_modo_color(matriz, modo, tonos)

    if rotacion == "flujo":
        angulos, magnitudes = calcular_campo_orientacion(img, grid)
        angulos_finales = construir_matriz_angulos(angulos, magnitudes)
    else:
        rng = np.random.default_rng(42)
        angulos_finales = rng.uniform(0, 360, size=(grid, grid))

    preview_file = f"{job_id}_preview.png"
    pdf_file = f"{job_id}_mosaico.pdf"
    guia_file = f"{job_id}_guia.pdf"

    generar_preview_con_flujo(
        matriz_final, huella, angulos_finales,
        os.path.join(OUTPUT_DIR, preview_file), celda_px=14,
    )
    generar_pdf_con_flujo(
        matriz_final, huella, angulos_finales,
        os.path.join(OUTPUT_DIR, pdf_file), tamano_mm=tamano_mm,
    )
    generar_guia_completa(matriz_final, os.path.join(OUTPUT_DIR, guia_file), tamano_mm)

    total_huellas = grid * grid
    horas_estimadas = round((total_huellas * 40) / 3600, 1)

    return render_template(
        "resultado.html",
        preview_file=preview_file,
        pdf_file=pdf_file,
        guia_file=guia_file,
        total_huellas=f"{total_huellas:,}",
        tonos=tonos,
        grid=grid,
        tamano_mm=int(tamano_mm),
        horas_estimadas=horas_estimadas,
        modo=modo,
        job_id=job_id,
    )


@app.route("/outputs/<path:filename>")
def outputs(filename):
    ruta = os.path.join(OUTPUT_DIR, filename)
    if not os.path.isfile(ruta):
        abort(404)
    return send_from_directory(OUTPUT_DIR, filename)


if __name__ == "__main__":
    # PORT lo define automáticamente el hosting en la nube (Render, Railway, etc.)
    # En tu computadora, si no existe esa variable, usa 5050 como antes.
    puerto = int(os.environ.get("PORT", 5050))
    modo_debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=puerto, debug=modo_debug)
