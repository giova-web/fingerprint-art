"""
Fingerprint Art -- Motor v2 (Fase 3)
======================================

Extiende el prototipo de la Fase 2: ahora cada celda del mosaico
se rellena con una HUELLA DACTILAR real (tintada del color de esa
celda), en vez de un simple circulo.

Novedades respecto a la Fase 2:
    - Carga una imagen de huella base (crestas oscuras sobre fondo claro)
    - "Tinta" la huella con el color de cada celda (las crestas toman
      el color, el fondo se vuelve transparente)
    - Rotacion opcional por celda (determinista, misma semilla = mismo resultado)
    - Cache de huellas tintadas por color unico -> rendimiento razonable
      incluso con cuadriculas grandes

Uso:
    python motor_v2_huellas.py --imagen foto.jpg --huella huella_base.png \
        --modo color --grid 60 --tonos 10 --rotar --salida mosaico.pdf
"""

import argparse
import io
import numpy as np
from PIL import Image
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

# Reutilizamos las funciones ya validadas en la Fase 2
from prototipo_motor import (
    cargar_imagen,
    dividir_en_celdas,
    aplicar_modo_color,
)


def cargar_huella(ruta, resolucion_trabajo=120):
    """
    Carga la huella base y la deja lista para tintar:
    - Escala de grises
    - Redimensionada a una resolución de trabajo fija (velocidad)
    """
    huella = Image.open(ruta).convert("L").resize(
        (resolucion_trabajo, resolucion_trabajo), Image.Resampling.LANCZOS
    )
    return huella


def tintar_huella(huella_gray, color_rgb):
    """
    Convierte la huella en escala de grises a una versión RGBA
    donde las crestas oscuras toman el color dado y el fondo
    claro se vuelve transparente.
    """
    arr = np.array(huella_gray).astype(np.float32)
    # invertir: oscuro (cresta) -> alpha alto; claro (fondo) -> alpha 0
    alpha = 255 - arr
    alpha = np.clip(alpha * 1.3, 0, 255).astype(np.uint8)  # realzar contraste de crestas

    r, g, b = color_rgb
    rgba = np.zeros((*arr.shape, 4), dtype=np.uint8)
    rgba[..., 0] = r
    rgba[..., 1] = g
    rgba[..., 2] = b
    rgba[..., 3] = alpha
    return Image.fromarray(rgba, "RGBA")


class CacheHuellasTintadas:
    """Evita re-tintar la misma huella para el mismo color una y otra vez."""

    def __init__(self, huella_base):
        self.huella_base = huella_base
        self._cache = {}

    def obtener(self, color_rgb):
        key = tuple(int(c) for c in color_rgb)
        if key not in self._cache:
            self._cache[key] = tintar_huella(self.huella_base, key)
        return self._cache[key]


def generar_preview_con_huellas(matriz_colores, huella_base, ruta_salida,
                                 celda_px=20, rotar=True, semilla=42):
    """
    Genera una vista previa PNG donde cada celda es la huella tintada,
    rotada opcionalmente.
    """
    grid_size = matriz_colores.shape[0]
    ancho_total = grid_size * celda_px

    lienzo = Image.new("RGBA", (ancho_total, ancho_total), (255, 255, 255, 255))
    cache = CacheHuellasTintadas(huella_base)
    rng = np.random.default_rng(semilla)

    for fila in range(grid_size):
        for col in range(grid_size):
            color = matriz_colores[fila, col]
            huella_tintada = cache.obtener(color)
            huella_tintada = huella_tintada.resize((celda_px, celda_px), Image.Resampling.LANCZOS)

            if rotar:
                angulo = float(rng.uniform(0, 360))
                huella_tintada = huella_tintada.rotate(angulo, resample=Image.Resampling.BICUBIC)

            x = col * celda_px
            y = fila * celda_px
            lienzo.alpha_composite(huella_tintada, (x, y))

    lienzo.convert("RGB").save(ruta_salida)


def generar_pdf_con_huellas(matriz_colores, huella_base, ruta_salida,
                             tamano_mm=200, rotar=True, semilla=42,
                             escala_huella=1.0):
    """
    Genera el PDF final: cada celda es la huella tintada del color
    correspondiente, con rotación determinista opcional.
    """
    grid_size = matriz_colores.shape[0]
    tamano_pt = tamano_mm * mm
    celda_pt = tamano_pt / grid_size
    tam_huella_pt = celda_pt * escala_huella

    c = canvas.Canvas(ruta_salida, pagesize=(tamano_pt, tamano_pt))
    cache = CacheHuellasTintadas(huella_base)
    rng = np.random.default_rng(semilla)

    for fila in range(grid_size):
        for col in range(grid_size):
            color = matriz_colores[fila, col]
            huella_tintada = cache.obtener(color)

            angulo = float(rng.uniform(0, 360)) if rotar else 0.0

            # posición del centro de la celda en puntos PDF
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
    parser = argparse.ArgumentParser(description="Motor v2: mosaico con huellas dactilares reales")
    parser.add_argument("--imagen", required=True)
    parser.add_argument("--huella", required=True, help="Imagen base de la huella dactilar")
    parser.add_argument("--modo", choices=["bw", "grayscale", "color", "custom"], default="color")
    parser.add_argument("--grid", type=int, default=40)
    parser.add_argument("--tonos", type=int, default=10)
    parser.add_argument("--tamano_mm", type=float, default=200)
    parser.add_argument("--rotar", action="store_true", help="Rotar cada huella aleatoriamente (determinista)")
    parser.add_argument("--celda_px", type=int, default=20, help="Tamaño de celda en la vista previa (px)")
    parser.add_argument("--salida", default="mosaico_huellas.pdf")
    parser.add_argument("--preview", default="preview_huellas.png")
    args = parser.parse_args()

    print(f"[1/6] Cargando imagen: {args.imagen}")
    img = cargar_imagen(args.imagen)

    print(f"[2/6] Cargando huella base: {args.huella}")
    huella = cargar_huella(args.huella)

    print(f"[3/6] Dividiendo en cuadrícula de {args.grid}x{args.grid}")
    matriz = dividir_en_celdas(img, args.grid)

    print(f"[4/6] Aplicando modo de color: {args.modo}")
    matriz_final = aplicar_modo_color(matriz, args.modo, args.tonos)

    print(f"[5/6] Generando vista previa: {args.preview}")
    generar_preview_con_huellas(matriz_final, huella, args.preview,
                                 celda_px=args.celda_px, rotar=args.rotar)

    print(f"[6/6] Generando PDF: {args.salida}")
    generar_pdf_con_huellas(matriz_final, huella, args.salida,
                             tamano_mm=args.tamano_mm, rotar=args.rotar)

    print("Listo.")


if __name__ == "__main__":
    main()
