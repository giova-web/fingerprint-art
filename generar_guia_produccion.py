"""
Fingerprint Art -- Guia de Produccion (Fase 2 / Etapa 2)
============================================================

Genera el documento que le dice al usuario COMO construir la obra,
no solo COMO se ve. Esto es lo que definimos desde el principio:

    "Necesitas: 4,826 huellas, 12 tonos, diametro 8mm.
     Tiempo estimado: 18 horas."

Produce un PDF de 2 (o mas) paginas:
    Pagina 1: la cuadricula de produccion -- cada celda muestra un
              circulo de color tenue + el numero de tono/color que
              le corresponde (para ubicarlo facil).
    Pagina 2: la leyenda -- tabla con cada numero de color, su
              muestra (swatch), codigo HEX, y cuantas celdas lo usan.
    Pagina 3: resumen del proyecto -- total de huellas, tonos,
              tiempo estimado, tamano final.

Uso:
    python generar_guia_produccion.py --imagen foto.jpg --modo color \
        --grid 50 --tonos 12 --tamano_mm 250 --salida guia_produccion.pdf
"""

import argparse
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color, black, white

from prototipo_motor import cargar_imagen, dividir_en_celdas, aplicar_modo_color


def construir_leyenda(matriz_colores):
    """
    Identifica los colores unicos usados en el mosaico, les asigna
    un numero de identificacion (ordenado por frecuencia, el color
    mas usado es el #1), y cuenta cuantas celdas usa cada uno.
    """
    grid_size = matriz_colores.shape[0]
    pixeles = matriz_colores.reshape(-1, 3)

    colores_unicos, conteos = np.unique(pixeles, axis=0, return_counts=True)

    # ordenar de mas frecuente a menos frecuente
    orden = np.argsort(-conteos)
    colores_unicos = colores_unicos[orden]
    conteos = conteos[orden]

    leyenda = {}
    for i, color in enumerate(colores_unicos):
        numero = i + 1
        leyenda[tuple(int(c) for c in color)] = {
            "numero": numero,
            "conteo": int(conteos[i]),
        }

    return leyenda


def generar_pagina_produccion(c, matriz_colores, leyenda, tamano_pt):
    """Página 1: cuadrícula con círculo tenue + número de color por celda."""
    grid_size = matriz_colores.shape[0]
    celda_pt = tamano_pt / grid_size
    radio_pt = (celda_pt / 2) * 0.85
    tam_fuente = max(3, min(celda_pt * 0.35, 7))

    c.setFont("Helvetica", tam_fuente)

    for fila in range(grid_size):
        for col in range(grid_size):
            color_tuple = tuple(int(v) for v in matriz_colores[fila, col])
            info = leyenda[color_tuple]
            numero = info["numero"]

            x = col * celda_pt + celda_pt / 2
            y = tamano_pt - (fila * celda_pt + celda_pt / 2)

            r, g, b = color_tuple
            # circulo tenue (30% opacidad simulada mezclando con blanco) para que el numero se lea
            r_tenue = r + (255 - r) * 0.55
            g_tenue = g + (255 - g) * 0.55
            b_tenue = b + (255 - b) * 0.55

            c.setFillColorRGB(r_tenue / 255, g_tenue / 255, b_tenue / 255)
            c.setStrokeColorRGB(0.6, 0.6, 0.6)
            c.setLineWidth(0.2)
            c.circle(x, y, radio_pt, stroke=1, fill=1)

            c.setFillColor(black)
            c.drawCentredString(x, y - tam_fuente / 3, str(numero))

    c.showPage()


def generar_pagina_leyenda(c, leyenda, tamano_pt):
    """Página 2: tabla de colores con número, swatch, HEX y cantidad de celdas."""
    margen = 15 * mm
    x = margen
    y = tamano_pt - margen
    alto_fila = 8 * mm
    ancho_swatch = 8 * mm

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(black)
    c.drawString(x, y, "Leyenda de colores")
    y -= 12 * mm

    c.setFont("Helvetica-Bold", 9)
    c.drawString(x, y, "#")
    c.drawString(x + 15 * mm, y, "Color")
    c.drawString(x + 35 * mm, y, "HEX")
    c.drawString(x + 65 * mm, y, "Huellas necesarias")
    y -= 6 * mm
    c.line(x, y + 3 * mm, tamano_pt - margen, y + 3 * mm)

    items = sorted(leyenda.items(), key=lambda kv: kv[1]["numero"])

    c.setFont("Helvetica", 9)
    for color_tuple, info in items:
        if y < margen + alto_fila:
            c.showPage()
            y = tamano_pt - margen
            c.setFont("Helvetica", 9)

        numero = info["numero"]
        conteo = info["conteo"]
        r, g, b = color_tuple
        hex_color = f"#{r:02X}{g:02X}{b:02X}"

        c.setFillColor(black)
        c.drawString(x, y, str(numero))

        c.setFillColorRGB(r / 255, g / 255, b / 255)
        c.rect(x + 15 * mm, y - 2 * mm, ancho_swatch, 5 * mm, fill=1, stroke=1)

        c.setFillColor(black)
        c.drawString(x + 35 * mm, y, hex_color)
        c.drawString(x + 65 * mm, y, str(conteo))

        y -= alto_fila

    c.showPage()


def generar_pagina_resumen(c, grid_size, leyenda, tamano_mm, diametro_mm, tamano_pt,
                            segundos_por_huella=40):
    """Página 3: resumen del proyecto — el 'Necesitas X huellas, Y horas'."""
    total_huellas = grid_size * grid_size
    num_tonos = len(leyenda)
    horas_estimadas = (total_huellas * segundos_por_huella) / 3600

    margen = 20 * mm
    y = tamano_pt - margen

    c.setFont("Helvetica-Bold", 16)
    c.drawString(margen, y, "Resumen del proyecto")
    y -= 15 * mm

    lineas = [
        f"Tamaño del cuadro final: {tamano_mm:.0f} x {tamano_mm:.0f} mm",
        f"Cuadrícula: {grid_size} x {grid_size} celdas",
        f"Total de huellas necesarias: {total_huellas:,}",
        f"Número de tonos/colores distintos: {num_tonos}",
        f"Diámetro aproximado por huella: {diametro_mm:.1f} mm",
        "",
        f"Tiempo estimado de producción: {horas_estimadas:.1f} horas",
        f"   (asumiendo ~{segundos_por_huella} segundos por huella)",
    ]

    c.setFont("Helvetica", 11)
    for linea in lineas:
        c.drawString(margen, y, linea)
        y -= 8 * mm

    c.showPage()


def generar_guia_completa(matriz_colores, ruta_salida, tamano_mm, segundos_por_huella=40):
    grid_size = matriz_colores.shape[0]
    tamano_pt = tamano_mm * mm
    diametro_mm = tamano_mm / grid_size * 0.85

    leyenda = construir_leyenda(matriz_colores)

    c = canvas.Canvas(ruta_salida, pagesize=(tamano_pt, tamano_pt))

    generar_pagina_produccion(c, matriz_colores, leyenda, tamano_pt)

    # paginas de leyenda y resumen en A4 (mas comodo de leer/imprimir en carta)
    c.setPageSize(A4)
    generar_pagina_leyenda(c, leyenda, A4[1])
    c.setPageSize(A4)
    generar_pagina_resumen(c, grid_size, leyenda, tamano_mm, diametro_mm, A4[1],
                            segundos_por_huella)

    c.save()
    return leyenda


def main():
    parser = argparse.ArgumentParser(description="Genera la guía de producción del mosaico")
    parser.add_argument("--imagen", required=True)
    parser.add_argument("--modo", choices=["bw", "grayscale", "color", "custom"], default="color")
    parser.add_argument("--grid", type=int, default=50)
    parser.add_argument("--tonos", type=int, default=12)
    parser.add_argument("--tamano_mm", type=float, default=250)
    parser.add_argument("--segundos_por_huella", type=float, default=40)
    parser.add_argument("--salida", default="guia_produccion.pdf")
    args = parser.parse_args()

    print(f"[1/4] Cargando imagen: {args.imagen}")
    img = cargar_imagen(args.imagen)

    print(f"[2/4] Dividiendo en cuadrícula de {args.grid}x{args.grid}")
    matriz = dividir_en_celdas(img, args.grid)

    print(f"[3/4] Aplicando modo de color: {args.modo}")
    matriz_final = aplicar_modo_color(matriz, args.modo, args.tonos)

    print(f"[4/4] Generando guía de producción: {args.salida}")
    leyenda = generar_guia_completa(matriz_final, args.salida, args.tamano_mm,
                                     args.segundos_por_huella)

    total = args.grid * args.grid
    horas = (total * args.segundos_por_huella) / 3600
    print(f"\nResumen: {total:,} huellas, {len(leyenda)} tonos, ~{horas:.1f} horas estimadas.")
    print("Listo.")


if __name__ == "__main__":
    main()
