# Fingerprint Art — Interfaz web (v0.1)

Aplicación web local que envuelve el motor de Fingerprint Art
(Fases 1–4) en una interfaz de arrastrar-y-generar.

## Requisitos

- Python 3.9 o superior

## Instalación

```bash
cd fingerprint_art_app
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bash
python app.py
```

Abre tu navegador en: **http://localhost:5050**

1. Sube una fotografía (JPG o PNG).
2. Elige el modo de color (color / escala de grises / blanco y negro).
3. Elige si la rotación de las huellas sigue el flujo real de la imagen
   (recomendado) o es aleatoria.
4. Ajusta la cuadrícula, el número de tonos y el tamaño final del cuadro.
5. Clic en "Generar composición".
6. Descarga el PDF de la obra y la guía de producción.

## Estructura del proyecto

```
fingerprint_art_app/
├── app.py                      # Servidor Flask (rutas y orquestación)
├── prototipo_motor.py          # Fase 1-2: motor base + color
├── motor_v2_huellas.py         # Fase 3: huellas reales tintadas
├── motor_v3_flujo.py           # Fase 4: rotación por campo de orientación
├── generar_guia_produccion.py  # Etapa 2: guía de producción (PDF)
├── huellas/                    # Huella(s) base disponibles
├── templates/                  # HTML (index y resultado)
├── static/                     # CSS + sello decorativo
├── uploads/                    # Fotos subidas (temporal, se puede vaciar)
└── outputs/                    # PDFs y previews generados (temporal)
```

## Notas

- El proceso es **determinista**: la misma foto + la misma configuración
  siempre produce exactamente el mismo resultado.
- Cuadrículas grandes (más de ~70×70) pueden tardar más en generarse,
  especialmente el PDF final.
- Los archivos en `uploads/` y `outputs/` se acumulan con cada uso;
  puedes borrarlos periódicamente sin afectar el funcionamiento de la app.

## Próximos pasos posibles

- Selector de huella base (biblioteca de varias huellas, no solo una).
- Paleta personalizada (modo "custom" del motor, aún no expuesto en la UI).
- Empaquetar como app de escritorio (Electron) reutilizando este mismo backend.
