# Cómo poner Fingerprint Art en línea y compartirla

Hay dos caminos. Elige según lo que necesites:

| | Opción A — Link temporal (ngrok) | Opción B — Hosting permanente (Render) |
|---|---|---|
| **Tiempo para configurar** | ~10 minutos | ~30-40 minutos |
| **¿Cuánto dura activo?** | Solo mientras tu compu esté prendida y la app corriendo | 24/7, sin depender de tu computadora |
| **Costo** | Gratis | Gratis (con límites razonables) |
| **Ideal para** | Probar hoy con un par de amigos/familia | Compartir de forma permanente, portafolio, uso real |

Te recomiendo: **empieza con la Opción A** para probar que todo funciona compartido con alguien más, y si te gusta el resultado, pasas a la **Opción B** para dejarlo funcionando de forma permanente.

---

## Opción A — Link temporal con ngrok (la más fácil)

ngrok crea un "túnel" desde internet hacia tu computadora. Mientras tu compu esté prendida y la app corriendo, cualquiera con el link puede usarla.

### Paso 1: Ten la app corriendo localmente

Si no lo has hecho ya:

```bash
cd fingerprint_art_app
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Confirma que funciona abriendo `http://localhost:5050` en tu navegador. Déjala corriendo, no cierres esta terminal.

### Paso 2: Crea una cuenta gratis en ngrok

1. Ve a **https://ngrok.com** y crea una cuenta gratuita.
2. Una vez dentro, en el panel te van a dar un comando con tu "authtoken", algo como:
   ```bash
   ngrok config add-authtoken TU_TOKEN_AQUI
   ```

### Paso 3: Instala ngrok

- **Mac** (con Homebrew): `brew install ngrok`
- **Windows**: descarga el `.exe` desde la web de ngrok y descomprímelo
- **Linux**: sigue las instrucciones de descarga en la misma página

### Paso 4: Corre el comando del authtoken

Pega en tu terminal el comando que te dio ngrok en el Paso 2 (solo se hace una vez).

### Paso 5: Abre el túnel

En **otra terminal nueva** (deja la de `python app.py` corriendo):

```bash
ngrok http 5050
```

Vas a ver algo como esto:

```
Forwarding    https://a1b2-190-123-45-67.ngrok-free.app -> http://localhost:5050
```

### Paso 6: Comparte ese link

Esa URL (`https://a1b2-....ngrok-free.app`) es pública. Cualquiera que la abra va a ver tu app de Fingerprint Art y puede subir su propia foto.

**Cosas importantes que debes saber:**
- Si cierras la terminal de ngrok, o apagas tu computadora, o cierras `python app.py`, el link deja de funcionar.
- En el plan gratis, cada vez que reinicias ngrok te da un link **diferente** — tendrías que volver a compartirlo.
- Cualquier persona con el link puede subir fotos a tu computadora (se guardan en la carpeta `outputs/`). Bórralas de vez en cuando, y no compartas el link públicamente si no quieres que extraños lo usen.

---

## Opción B — Hosting permanente y gratis con Render

Esto deja tu app funcionando en internet todo el tiempo, con su propio link fijo, sin depender de tu computadora.

### Paso 1: Crea una cuenta en GitHub (si no tienes)

Ve a **https://github.com** y crea una cuenta gratuita.

### Paso 2: Sube el proyecto a GitHub

**Si nunca has usado GitHub:**

1. En github.com, clic en **"New repository"**.
2. Nómbralo, por ejemplo, `fingerprint-art`.
3. Déjalo en "Public" (o "Private" si prefieres, Render funciona con ambos).
4. Clic en "Create repository".
5. En tu computadora, dentro de la carpeta `fingerprint_art_app`, corre:

```bash
git init
git add .
git commit -m "Primera versión de Fingerprint Art"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/fingerprint-art.git
git push -u origin main
```

(Reemplaza `TU_USUARIO` por tu usuario de GitHub. Si es la primera vez que usas git en tu compu, te va a pedir configurar tu nombre y correo — sigue las instrucciones que te muestre en pantalla.)

### Paso 3: Crea una cuenta en Render

Ve a **https://render.com** y crea una cuenta gratuita (puedes usar tu cuenta de GitHub para entrar más rápido).

### Paso 4: Crea un nuevo "Web Service"

1. En el panel de Render, clic en **"New +"** → **"Web Service"**.
2. Conecta tu cuenta de GitHub si te lo pide.
3. Selecciona el repositorio `fingerprint-art` que acabas de subir.

### Paso 5: Configura el servicio

Render suele detectar los ajustes automáticamente porque el proyecto ya incluye:
- `requirements.txt` (le dice qué instalar)
- `Procfile` (le dice cómo arrancar la app)

Verifica que quede así:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app --timeout 120`
- **Plan:** Free

Clic en **"Create Web Service"**.

### Paso 6: Espera el deploy

Render va a instalar todo y arrancar tu app. Toma unos minutos. Cuando termine, te da una URL como:

```
https://fingerprint-art.onrender.com
```

Esa es tu app, en línea, permanente. Compártela con quien quieras.

### Cosas importantes que debes saber del plan gratis de Render

- **Se "duerme" tras 15 minutos sin uso.** La primera visita después de estar dormida tarda ~30-50 segundos en despertar (las siguientes son normales). Es normal, no está roto.
- **Recursos limitados.** Con cuadrículas muy grandes (80×80, 90×90) el proceso puede tardar más o incluso fallar por límite de memoria. Para compartir con otras personas, es más seguro dejar la cuadrícula en 40-50 por defecto.
- **Los archivos no son permanentes.** Cada vez que Render reinicia el servicio (duerme y despierta, o hay un nuevo deploy), se borra lo que esté en `uploads/` y `outputs/`. Esto es normal y hasta conveniente para privacidad — pero significa que un PDF generado no queda ahí guardado para siempre; cada quien debe descargarlo en el momento.

---

## Sobre compartirla con otras personas (en cualquiera de las dos opciones)

- Cualquiera con el link puede subir **su propia foto** y generar su propia composición — no ven las fotos ni resultados de otros usuarios, cada quien tiene su propia "ficha" (`job_id`) al generar.
- No hay control de quién entra: si compartes el link, literalmente cualquiera con esa URL puede usarlo. Para un uso informal con amigos/familia está bien. Si más adelante quieres restringirlo (por ejemplo, con una contraseña simple), lo podemos agregar.
- Ten en cuenta que estás procesando fotos de otras personas en tu propio hosting (o tu propia compu, en el caso de ngrok) — es buena práctica avisarles que la imagen se sube a un servidor para procesarse.

---

## ¿Cuál elijo si nunca he hecho esto?

Empieza por **ngrok** hoy mismo para probar el concepto con 2-3 personas. Si te gusta cómo se siente y quieres dejarlo disponible de forma permanente (por ejemplo, para mostrarlo como portafolio o que cualquiera lo use cuando quiera), entonces inviertes el tiempo en configurar **Render**.
