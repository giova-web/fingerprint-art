"""
Fingerprint Art -- Motor v3 (Fase 4: Inteligencia artistica)
================================================================

Hasta ahora cada huella se rotaba al azar. Aqui calculamos el
CAMPO DE ORIENTACION de la imagen -- literalmente la misma tecnica
que usan los algoritmos de reconocimiento de huellas dactilares
para mapear la direccion de las crestas -- y usamos ese angulo
para orientar cada huella del mosaico.

Resultado: las huellas siguen la direccion real del cabello, los
bordes del rostro, los pliegues de la ropa, etc. en vez de verse
aleatorias.

Metodo (estandar en vision por computadora):
    1. Calcular gradiente de la imagen (Sobel) en X e Y.
    2. "Duplicar" el angulo antes de promediar (Gxx = Gx^2 - Gy^2,
       Gxy = 2*Gx*Gy). Esto es necesario porque una orientacion de
       borde no tiene "sentido" (0 grados y 180 grados son la misma
       orientacion), y promediar angulos crudos se cancelaria.
    3. Suavizar y promediar por celda.
    4. theta = 0.5 * atan2(promedio_Gxy, promedio_Gxx) -> el angulo
       de orientacion real de esa zona de la imagen.
    5. En zonas planas (sin bordes, ej. fondo liso) el gradiente es
       casi cero y confiar en el angulo daria resultados ruidosos,
       asi que ahi usamos una leve rotacion aleatoria (deterministica)
       para que no se vea artificialmente perfecto.

Uso:
    python motor_v3_flujo.py --imagen foto.jpg --huella huella_base.png \
        --modo color --grid 50 --tonos 12 --salida mosaico_flujo.pdf
"""

import argparse
import cv2
import numpy as np
from PIL import Image

from prototipo_motor import cargar_imagen, dividir_en_celdas, aplicar_modo_color
from motor_v2_huellas import (
    cargar_huella,
    CacheHuellasTintadas,
    generar_preview_con_huellas as _generar_preview_random,
    generar_pdf_con_huellas as _generar_pdf_random,
)
import io
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader


def calcular_campo_orientacion(img_pil, grid_size, suavizado=9):
    """
    Devuelve dos matrices de grid_size x grid_size:
    - angulos: el ángulo de orientación (en grados) de cada celda
    - magnitudes: qué tan fuerte es el borde en esa celda (0-1, normalizado)
    """
    gray = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2GRAY).astype(np.float32)

    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)

    # truco estándar: duplicar el ángulo antes de promediar (evita cancelación)
    gxx = gx * gx - gy * gy
    gxy = 2 * gx * gy

    gxx = cv2.GaussianBlur(gxx, (suavizado, suavizado), 0)
    gxy = cv2.GaussianBlur(gxy, (suavizado, suavizado), 0)

    magnitud = np.sqrt(gx**2 + gy**2)
    magnitud = cv2.GaussianBlur(magnitud, (suavizado, suavizado), 0)

    gxx_small = cv2.resize(gxx, (grid_size, grid_size), interpolation=cv2.INTER_AREA)
    gxy_small = cv2.resize(gxy, (grid_size, grid_size), interpolation=cv2.INTER_AREA)
    mag_small = cv2.resize(magnitud, (grid_size, grid_size), interpolation=cv2.INTER_AREA)

    theta = 0.5 * np.arctan2(gxy_small, gxx_small)
    angulos = np.degrees(theta)

    # normalizar magnitud 0-1
    if mag_small.max() > 0:
        mag_small = mag_small / mag_small.max()

    return angulos, mag_small


def construir_matriz_angulos(angulos, magnitudes, umbral=0.12, semilla=42):
    """
    Combina el ángulo calculado por bordes con una leve rotación
    aleatoria en zonas planas (donde el borde es muy débil y confiar
    en él se vería ruidoso). Todo determinista.
    """
    grid_size = angulos.shape[0]
    rng = np.random.default_rng(semilla)
    aleatorios = rng.uniform(0, 360, size=(grid_size, grid_size))

    mascara_plana = magnitudes < umbral
    resultado = np.where(mascara_plana, aleatorios, angulos)
    return resultado


def generar_preview_con_flujo(matriz_colores, huella_base, angulos_finales, ruta_salida, celda_px=20):
    grid_size = matriz_colores.shape[0]
    ancho_total = grid_size * celda_px

    lienzo = Image.new("RGBA", (ancho_total, ancho_total), (255, 255, 255, 255))
    cache = CacheHuellasTintadas(huella_base)

    for fila in range(grid_size):
        for col in range(grid_size):
            color = matriz_colores[fila, col]
            huella_tintada = cache.obtener(color)
            huella_tintada = huella_tintada.resize((celda_px, celda_px), Image.Resampling.LANCZOS)

            angulo = float(angulos_finales[fila, col])
            huella_tintada = huella_tintada.rotate(angulo, resample=Image.Resampling.BICUBIC)

            x = col * celda_px
            y = fila * celda_px
            lienzo.alpha_composite(huella_tintada, (x, y))

    lienzo.convert("RGB").save(ruta_salida)


def generar_pdf_con_flujo(matriz_colores, huella_base, angulos_finales, ruta_salida,
                           tamano_mm=200, escala_huella=1.0):
    grid_size = matriz_colores.shape[0]
    tamano_pt = tamano_mm * mm
    celda_pt = tamano_pt / grid_size
    tam_huella_pt = celda_pt * escala_huella

    c = canvas.Canvas(ruta_salida, pagesize=(tamano_pt, tamano_pt))
    cache = CacheHuellasTintadas(huella_base)

    for fila in range(grid_size):
        for col in range(grid_size):
            color = matriz_colores[fila, col]
            huella_tintada = cache.obtener(color)
            angulo = float(angulos_finales[fila, col])

            x_centro = col * celda_pt + celda_pt / 2
            y_centro = tamano_pt - (fila * celda_pt + celda_pt / 2)

            buf = io.BytesIO()
            huella_tintada.save(buf, format="PNG")
            buf.seek(0)
            img_reader = ImageReader(buf)

            c.saveState()
            c.translate(x_centro, y_centro)
            c.rotate(angulo)
            c.drawImage(
                img_reader,
                -tam_huella_pt / 2, -tam_huella_pt / 2,
                width=tam_huella_pt, height=tam_huella_pt,
                mask="auto",
            )
            c.restoreState()

    c.save()


def main():
    parser = argparse.ArgumentParser(description="Motor v3: huellas orientadas por el flujo real de la imagen")
    parser.add_argument("--imagen", required=True)
    parser.add_argument("--huella", required=True)
    parser.add_argument("--modo", choices=["bw", "grayscale", "color", "custom"], default="color")
    parser.add_argument("--grid", type=int, default=50)
    parser.add_argument("--tonos", type=int, default=12)
    parser.add_argument("--tamano_mm", type=float, default=250)
    parser.add_argument("--umbral_plano", type=float, default=0.12,
                         help="Por debajo de este umbral de magnitud de borde, se usa rotación aleatoria")
    parser.add_argument("--celda_px", type=int, default=18)
    parser.add_argument("--salida", default="mosaico_flujo.pdf")
    parser.add_argument("--preview", default="preview_flujo.png")
    parser.add_argument("--mapa_orientacion", default=None,
                         help="Si se indica, guarda una visualización del campo de orientación calculado")
    args = parser.parse_args()

    print(f"[1/7] Cargando imagen: {args.imagen}")
    img = cargar_imagen(args.imagen)

    print(f"[2/7] Cargando huella base: {args.huella}")
    huella = cargar_huella(args.huella)

    print(f"[3/7] Calculando campo de orientación (bordes/flujo de la imagen)")
    angulos, magnitudes = calcular_campo_orientacion(img, args.grid)

    print(f"[4/7] Combinando orientación con zonas planas (umbral={args.umbral_plano})")
    angulos_finales = construir_matriz_angulos(angulos, magnitudes, umbral=args.umbral_plano)

    print(f"[5/7] Dividiendo en cuadrícula de {args.grid}x{args.grid} y aplicando color: {args.modo}")
    matriz = dividir_en_celdas(img, args.grid)
    matriz_final = aplicar_modo_color(matriz, args.modo, args.tonos)

    print(f"[6/7] Generando vista previa: {args.preview}")
    generar_preview_con_flujo(matriz_final, huella, angulos_finales, args.preview, celda_px=args.celda_px)

    print(f"[7/7] Generando PDF: {args.salida}")
    generar_pdf_con_flujo(matriz_final, huella, angulos_finales, args.salida, tamano_mm=args.tamano_mm)

    if args.mapa_orientacion:
        # visualización de debug: líneas mostrando la dirección calculada
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(8, 8))
        ax.imshow(img)
        grid_size = angulos_finales.shape[0]
        paso_x = img.width / grid_size
        paso_y = img.height / grid_size
        largo = min(paso_x, paso_y) * 0.4
        for fila in range(0, grid_size, 2):
            for col in range(0, grid_size, 2):
                cx = col * paso_x + paso_x / 2
                cy = fila * paso_y + paso_y / 2
                ang_rad = np.radians(angulos_finales[fila, col])
                dx = np.cos(ang_rad) * largo
                dy = np.sin(ang_rad) * largo
                ax.plot([cx - dx, cx + dx], [cy - dy, cy + dy], color="red", linewidth=0.6)
        ax.axis("off")
        plt.tight_layout()
        plt.savefig(args.mapa_orientacion, dpi=120)
        print(f"Mapa de orientación guardado en: {args.mapa_orientacion}")

    print("Listo.")


if __name__ == "__main__":
    main()
