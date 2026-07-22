"""
Fingerprint Art -- Prototipo del motor (Fase 2)
=================================================

Objetivo de esta fase (según el plan acordado):
    Foto -> reducir a grid N x N -> cada celda = un circulo con el color
    promedio de esa celda -> exportar como PDF.

Esto NO usa huellas todavia (eso es la Fase 3). Aqui solo validamos que
el pipeline completo funciona: leer imagen, generar cuadricula, calcular
color por celda, aplicar el modo de paleta elegido, y exportar un PDF
a tamano real.

Modos de color soportados (definidos en la Especificacion Tecnica v1.0):
    - "bw"        Blanco y negro (2 tonos)
    - "grayscale" Escala de grises (N niveles configurables)
    - "color"     Color completo (cuantizado a K colores dominantes)
    - "custom"    Paleta personalizada (lista de colores RGB dada por el usuario)

Uso:
    python prototipo_motor.py --imagen foto.jpg --modo color --grid 60 --salida mosaico.pdf
"""

import argparse
import numpy as np
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def cargar_imagen(ruta):
    """Carga la imagen y la convierte a RGB."""
    img = Image.open(ruta).convert("RGB")
    return img


def dividir_en_celdas(img, grid_size):
    """
    Reduce la imagen a una matriz de grid_size x grid_size,
    donde cada pixel resultante ya es el color promedio de esa
    región de la imagen original (usando un resize con filtro
    de área, que promedia bloques de píxeles).
    """
    img_pequena = img.resize((grid_size, grid_size), Image.Resampling.BOX)
    return np.array(img_pequena)  # shape: (grid_size, grid_size, 3)


def cuantizar_kmeans(matriz_colores, k):
    """
    Reduce los colores de la matriz a K colores dominantes usando k-means simple.
    matriz_colores: array (N, N, 3)
    Devuelve: array (N, N, 3) con cada celda reasignada a uno de los K colores.
    """
    pixeles = matriz_colores.reshape(-1, 3).astype(np.float32)

    # Inicializar centroides tomando K muestras al azar de los píxeles reales
    rng = np.random.default_rng(42)  # semilla fija -> resultado determinista
    idx_iniciales = rng.choice(len(pixeles), size=k, replace=False)
    centroides = pixeles[idx_iniciales].copy()

    for _ in range(15):  # iteraciones fijas -> determinista
        distancias = np.linalg.norm(pixeles[:, None, :] - centroides[None, :, :], axis=2)
        asignaciones = np.argmin(distancias, axis=1)
        for c in range(k):
            puntos = pixeles[asignaciones == c]
            if len(puntos) > 0:
                centroides[c] = puntos.mean(axis=0)

    pixeles_cuantizados = centroides[asignaciones]
    return pixeles_cuantizados.reshape(matriz_colores.shape).astype(np.uint8)


def aplicar_modo_color(matriz_colores, modo, num_tonos, paleta_custom=None):
    """
    Aplica el modo de color elegido sobre la matriz de colores por celda.
    """
    if modo == "bw":
        gris = matriz_colores.mean(axis=2)
        bw = np.where(gris > 127, 255, 0)
        resultado = np.stack([bw, bw, bw], axis=2).astype(np.uint8)
        return resultado

    elif modo == "grayscale":
        gris = matriz_colores.mean(axis=2)
        # Cuantizar a num_tonos niveles de gris
        niveles = np.linspace(0, 255, num_tonos)
        indices = np.digitize(gris, niveles) - 1
        indices = np.clip(indices, 0, num_tonos - 1)
        gris_cuantizado = niveles[indices]
        resultado = np.stack([gris_cuantizado] * 3, axis=2).astype(np.uint8)
        return resultado

    elif modo == "color":
        return cuantizar_kmeans(matriz_colores, num_tonos)

    elif modo == "custom":
        if not paleta_custom:
            raise ValueError("Modo 'custom' requiere --paleta con colores RGB")
        paleta = np.array(paleta_custom, dtype=np.float32)
        pixeles = matriz_colores.reshape(-1, 3).astype(np.float32)
        distancias = np.linalg.norm(pixeles[:, None, :] - paleta[None, :, :], axis=2)
        asignaciones = np.argmin(distancias, axis=1)
        resultado = paleta[asignaciones].reshape(matriz_colores.shape).astype(np.uint8)
        return resultado

    else:
        raise ValueError(f"Modo de color desconocido: {modo}")


def generar_pdf(matriz_colores, ruta_salida, tamano_mm=200, diametro_relativo=0.85):
    """
    Genera un PDF donde cada celda de la matriz es un círculo de ese color,
    a tamaño real, en una página cuadrada de tamano_mm x tamano_mm.
    """
    grid_size = matriz_colores.shape[0]
    tamano_pt = tamano_mm * mm
    celda_pt = tamano_pt / grid_size
    radio_pt = (celda_pt / 2) * diametro_relativo

    c = canvas.Canvas(ruta_salida, pagesize=(tamano_pt, tamano_pt))

    for fila in range(grid_size):
        for col in range(grid_size):
            r, g, b = matriz_colores[fila, col]
            x = col * celda_pt + celda_pt / 2
            # Invertir eje Y: PDF crece hacia arriba, imagen hacia abajo
            y = tamano_pt - (fila * celda_pt + celda_pt / 2)

            c.setFillColorRGB(r / 255, g / 255, b / 255)
            c.setStrokeColorRGB(0, 0, 0)
            c.setLineWidth(0.1)
            c.circle(x, y, radio_pt, stroke=1, fill=1)

    c.save()


def generar_preview_png(matriz_colores, ruta_salida, escala=10):
    """
    Genera una vista previa rápida en PNG (sin necesidad de abrir el PDF),
    útil para iterar rápido durante el desarrollo.
    """
    grid_size = matriz_colores.shape[0]
    img_preview = Image.fromarray(matriz_colores, "RGB").resize(
        (grid_size * escala, grid_size * escala), Image.Resampling.NEAREST
    )
    img_preview.save(ruta_salida)


def main():
    parser = argparse.ArgumentParser(description="Prototipo del motor Fingerprint Art")
    parser.add_argument("--imagen", required=True, help="Ruta a la imagen de entrada (JPG/PNG)")
    parser.add_argument("--modo", choices=["bw", "grayscale", "color", "custom"], default="color")
    parser.add_argument("--grid", type=int, default=60, help="Tamaño de la cuadrícula (N x N celdas)")
    parser.add_argument("--tonos", type=int, default=8, help="Número de tonos/colores (grayscale o color)")
    parser.add_argument("--tamano_mm", type=float, default=200, help="Tamaño del cuadro final en mm")
    parser.add_argument("--salida", default="mosaico.pdf", help="Ruta del PDF de salida")
    parser.add_argument("--preview", default="preview.png", help="Ruta de la vista previa PNG")
    args = parser.parse_args()

    print(f"[1/5] Cargando imagen: {args.imagen}")
    img = cargar_imagen(args.imagen)

    print(f"[2/5] Dividiendo en cuadrícula de {args.grid}x{args.grid} celdas")
    matriz = dividir_en_celdas(img, args.grid)

    print(f"[3/5] Aplicando modo de color: {args.modo}")
    matriz_final = aplicar_modo_color(matriz, args.modo, args.tonos)

    print(f"[4/5] Generando vista previa: {args.preview}")
    generar_preview_png(matriz_final, args.preview)

    print(f"[5/5] Generando PDF: {args.salida}")
    generar_pdf(matriz_final, args.salida, tamano_mm=args.tamano_mm)

    print("Listo.")


if __name__ == "__main__":
    main()
