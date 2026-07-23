/* ============================================================
   Fingerprint Art -- i18n (español / inglés)
   Traducción del lado del cliente. La elección se guarda en
   localStorage, así que persiste al pasar de la página del
   formulario a la del resultado (que se genera vía POST y no
   puede recargarse por GET sin perder los datos).
   ============================================================ */

window.i18n = (function () {
  const DICT = {
    es: {
      page_title_index: "Fingerprint Art — Generador",
      page_title_result: "Fingerprint Art — Resultado",
      eyebrow: "Expediente de composición · Fingerprint Art",
      tagline:
        "Convierte una fotografía en una obra compuesta por huellas dactilares. " +
        "Sube la imagen, define la ficha técnica y genera el mosaico listo para imprimir.",
      dz_title: "📎 Adjuntar fotografía (JPG o PNG)",
      no_file: "Ningún archivo seleccionado",
      label_modo: "Modo de color",
      modo_color: "Color",
      modo_gray: "Escala de grises",
      modo_bw: "Blanco y negro",
      label_rotacion: "Rotación de huellas",
      rot_flujo: "Por flujo de la imagen (recomendado)",
      rot_random: "Aleatoria",
      label_grid: "Cuadrícula (N × N)",
      hint_grid: "Más celdas = más detalle, más tiempo de producción.",
      label_tonos: "Número de tonos",
      hint_tonos: "Colores/tonos distintos de huella a usar.",
      label_size: "Tamaño final del cuadro (mm)",
      btn_generar: "Generar composición →",
      processing: "Procesando… (puede tardar un minuto)",
      footer_engine:
        "MOTOR: fingerprint-mosaic-engine v3 · Rotación por campo de orientación (Sobel + promedio de ángulo doble)",
      footer_determinista:
        "Proceso 100% determinista — la misma foto y configuración siempre produce el mismo resultado.",
      err_no_file: "⚠ Sube una fotografía para continuar.",
      err_bad_format: "⚠ Formato no soportado. Usa JPG o PNG.",

      file_no: "FICHA N.°",
      mode: "MODO:",
      result_status: "Composición generada",
      stat_huellas: "Huellas",
      stat_tonos: "Tonos",
      stat_size: "Tamaño",
      stat_prod: "Producción est.",
      dl_obra: "⬇ Descargar obra (PDF)",
      dl_guia: "⬇ Descargar guía de producción",
      back: "← Generar otra composición",
      result_footer:
        "El PDF de la obra está a tamaño real ({size} × {size} mm). " +
        "La guía de producción incluye la cuadrícula numerada, la leyenda de colores y el tiempo estimado.",
    },
    en: {
      page_title_index: "Fingerprint Art — Generator",
      page_title_result: "Fingerprint Art — Result",
      eyebrow: "Composition case file · Fingerprint Art",
      tagline:
        "Turn a photograph into an artwork made of fingerprints. " +
        "Upload the image, set the specs, and generate the print-ready mosaic.",
      dz_title: "📎 Attach photograph (JPG or PNG)",
      no_file: "No file selected",
      label_modo: "Color mode",
      modo_color: "Color",
      modo_gray: "Grayscale",
      modo_bw: "Black & white",
      label_rotacion: "Fingerprint rotation",
      rot_flujo: "Follow image flow (recommended)",
      rot_random: "Random",
      label_grid: "Grid (N × N)",
      hint_grid: "More cells = more detail, more production time.",
      label_tonos: "Number of tones",
      hint_tonos: "Distinct fingerprint colors/tones to use.",
      label_size: "Final artwork size (mm)",
      btn_generar: "Generate composition →",
      processing: "Processing… (this may take a minute)",
      footer_engine:
        "ENGINE: fingerprint-mosaic-engine v3 · Orientation-field rotation (Sobel + double-angle averaging)",
      footer_determinista:
        "100% deterministic process — the same photo and settings always produce the same result.",
      err_no_file: "⚠ Upload a photograph to continue.",
      err_bad_format: "⚠ Unsupported format. Use JPG or PNG.",

      file_no: "FILE No.",
      mode: "MODE:",
      result_status: "Composition generated",
      stat_huellas: "Fingerprints",
      stat_tonos: "Tones",
      stat_size: "Size",
      stat_prod: "Est. production",
      dl_obra: "⬇ Download artwork (PDF)",
      dl_guia: "⬇ Download production guide",
      back: "← Generate another composition",
      result_footer:
        "The artwork PDF is at real size ({size} × {size} mm). " +
        "The production guide includes the numbered grid, the color legend, and the estimated time.",
    },
  };

  const STORAGE_KEY = "fp_lang";
  const listeners = [];
  let current =
    localStorage.getItem(STORAGE_KEY) ||
    document.documentElement.getAttribute("lang") ||
    "es";
  if (!DICT[current]) current = "es";

  function t(key, vars) {
    const dict = DICT[current] || DICT.es;
    let str = dict[key];
    if (str === undefined) return key;
    if (vars) {
      str = str.replace(/\{(\w+)\}/g, (m, k) => (vars[k] != null ? vars[k] : m));
    }
    return str;
  }

  function apply() {
    document.documentElement.setAttribute("lang", current);

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      // No sobrescribir el nombre del archivo elegido por el usuario.
      if (el.dataset.hasFile) return;
      const vars = el.dataset.i18nVars ? JSON.parse(el.dataset.i18nVars) : null;
      el.textContent = t(el.dataset.i18n, vars);
    });

    document.querySelectorAll("[data-i18n-attr]").forEach((el) => {
      el.dataset.i18nAttr.split(";").forEach((pair) => {
        const [attr, key] = pair.split(":").map((s) => s.trim());
        if (attr && key) el.setAttribute(attr, t(key));
      });
    });

    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.langBtn === current);
    });

    listeners.forEach((fn) => fn(current));
  }

  function set(lang) {
    if (!DICT[lang]) return;
    current = lang;
    localStorage.setItem(STORAGE_KEY, lang);
    apply();
  }

  function onChange(fn) {
    listeners.push(fn);
  }

  document.addEventListener("DOMContentLoaded", () => {
    apply();
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.addEventListener("click", () => set(btn.dataset.langBtn));
    });
  });

  return { t, set, apply, onChange, get: () => current };
})();
