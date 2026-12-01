# -*- coding: utf-8 -*-
"""
Buzon de Preguntas - Asistente de Estudio

Vigila la carpeta `buzon_preguntas/` en busca de imagenes nuevas. Cuando
aparece una imagen (por ejemplo, una foto de un ejercicio o pregunta de tus
propios apuntes o material de estudio), la envia a Gemini (gemini_look.py)
para obtener una explicacion razonada pensada para APRENDER, no para
copiar respuestas en un examen.

Salida:
  - Notificacion de escritorio indicando que la explicacion esta lista.
  - Registro completo (fecha, imagen, resumen, explicacion) en `respuestas.txt`.
  - Mismo contenido mostrado por consola.
"""

import base64
import json
import mimetypes
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

BASE_DIR = Path(__file__).resolve().parent
BUZON = BASE_DIR / "buzon_preguntas"
LOG_FILE = BASE_DIR / "respuestas.txt"

EXTENSIONES_OK = {".png", ".jpg", ".jpeg", ".webp"}
EXTENSIONES_TEMP = {".tmp", ".crdownload", ".part", ".download"}
ESPERA_TRAS_DETECCION = 1.0  # segundos, para dejar que la copia termine

PROMPT = (
    "Lee la imagen en la ruta absoluta: {path}\n\n"
    "Responde UNICAMENTE con un objeto JSON valido (sin markdown, sin texto extra) con "
    "exactamente esta clave:\n"
    '{{"notificacion": "aviso breve de <=180 caracteres en espanol con la respuesta correcta y el concepto clave que la justifica"}}\n\n'
    "Ej: 'Correcta: A - N:M crea tabla propia con PK compuesta por ambas FK'. "
    "Si es de desarrollo, resume la idea clave. "
    "Si la imagen no contiene una pregunta legible, dilo.\n"
)


def log(msg: str) -> None:
    print(msg, flush=True)


def registrar(nombre: str, notif: str, detalle: str) -> None:
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    bloque = (
        f"\n{'=' * 70}\n"
        f"Fecha:     {fecha}\n"
        f"Imagen:    {nombre}\n"
        f"Resumen:   {notif}\n"
        f"Detalle:\n{detalle}\n"
    )
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(bloque)
    print(bloque, flush=True)


def notificar(titulo: str, cuerpo: str) -> None:
    cuerpo = (cuerpo or "")[:200]
    try:
        if sys.platform.startswith("win"):
            try:
                from winotify import Notification

                Notification(app_id="Buzon de Preguntas", title=titulo, msg=cuerpo).show()
                return
            except Exception:
                safe_t = titulo.replace("'", "''")
                safe_b = cuerpo.replace("'", "''")
                subprocess.run(
                    [
                        "powershell", "-NoProfile", "-Command",
                        "[reflection.assembly]::loadwithpartialname('System.Windows.Forms') | Out-Null; "
                        f"[System.Windows.Forms.MessageBox]::Show('{safe_b}','{safe_t}') | Out-Null",
                    ],
                    check=False,
                    timeout=10,
                )
        elif sys.platform == "darwin":
            safe = cuerpo.replace('"', '\\"')
            safe_t = titulo.replace('"', '\\"')
            subprocess.run(
                ["osascript", "-e", f'display notification "{safe}" with title "{safe_t}"'],
                check=False,
                timeout=10,
            )
        else:
            subprocess.run(["notify-send", titulo, cuerpo], check=False, timeout=10)
    except Exception as e:
        log(f"[!] No se pudo lanzar la notificacion: {e}")


def extraer_json(texto: str) -> dict:
    texto = texto.strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", texto, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {"notificacion": "Explicacion lista (ver respuestas.txt)", "detalle": texto}


GEMINI_LOOK = BASE_DIR / "gemini_look.py"


def consultar_gemini(imagen: Path) -> dict:
    prompt = PROMPT.format(path=imagen.name)
    proc = subprocess.run(
        [sys.executable, str(GEMINI_LOOK), str(imagen), prompt],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        env={**os.environ, "GEMINI_LOOK_THINKING": "low"},  # ~3s instead of ~10-20s
    )
    if proc.returncode != 0:
        raise RuntimeError(f"gemini salio con codigo {proc.returncode}: {proc.stderr.strip() or proc.stdout.strip()}")
    return extraer_json(proc.stdout)


def consultar_claude(imagen: Path) -> dict:
    # Use the claude.ai login, not an API key inherited from the environment
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    # Image goes inside the message (1 turn, no Read tool); Haiku, no MCP/skills/hooks: ~6s, ~3k tokens
    msg = {"type": "user", "message": {"role": "user", "content": [
        {"type": "image", "source": {"type": "base64",
                                     "media_type": mimetypes.guess_type(imagen.name)[0] or "image/png",
                                     "data": base64.b64encode(imagen.read_bytes()).decode()}},
        {"type": "text", "text": PROMPT.format(path=imagen.name)},
    ]}}
    proc = subprocess.run(
        ["claude", "-p", "--model", "haiku", "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
         "--settings", '{"disableAllHooks": true}', "--no-session-persistence",
         "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
         "--system-prompt", "Eres un tutor. Responde solo con el JSON pedido."],
        input=json.dumps(msg) + "\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
        cwd=str(BASE_DIR),
        env=env,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"claude salio con codigo {proc.returncode}: {proc.stderr.strip() or proc.stdout.strip()}")
    for linea in reversed(proc.stdout.splitlines()):
        try:
            d = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if d.get("type") == "result":
            if d.get("is_error"):
                raise RuntimeError(f"claude devolvio un error: {d.get('result')}")
            return extraer_json(d.get("result") or "")
    raise RuntimeError(f"claude no devolvio resultado: {proc.stdout[-300:]}")


gemini_pausado_hasta = 0.0  # after a daily-quota error, skip Gemini until this time


def consultar(imagen: Path) -> dict:
    global gemini_pausado_hasta
    if time.time() >= gemini_pausado_hasta:
        try:
            return consultar_gemini(imagen)
        except Exception as e:  # daily quota (429), no connection, timeout...
            if "cuota diaria agotada" in str(e):
                # quota resets around 9:00 Spain time; checking hourly costs one fast failure
                gemini_pausado_hasta = time.time() + 3600
                log("[!] Cuota diaria de Gemini agotada: uso Claude directamente durante 1 hora.")
            else:
                log(f"[!] Gemini fallo, uso Claude: {str(e)[:200]}")
    return consultar_claude(imagen)


class Handler(FileSystemEventHandler):
    def __init__(self) -> None:
        super().__init__()
        self.procesados: set[str] = set()

    def _valida(self, nombre: str) -> bool:
        if nombre.startswith("."):
            return False
        suf = Path(nombre).suffix.lower()
        if suf in EXTENSIONES_TEMP:
            return False
        return suf in EXTENSIONES_OK

    def _manejar(self, ruta: str) -> None:
        nombre = os.path.basename(ruta)
        if not self._valida(nombre):
            return
        ruta_abs = str(Path(ruta).resolve())
        if ruta_abs in self.procesados:
            return
        time.sleep(ESPERA_TRAS_DETECCION)
        if not Path(ruta_abs).exists():
            return
        self.procesados.add(ruta_abs)
        log(f"[+] Nueva imagen detectada: {nombre}")
        try:
            data = consultar(Path(ruta_abs))
            notif = str(data.get("notificacion", "Explicacion lista")).strip()
            detalle = str(data.get("detalle", "")).strip()
            registrar(nombre, notif, detalle)
            notificar("Buzon de Preguntas", notif)
        except Exception as e:
            log(f"[ERROR] Procesando {nombre}: {e}")
            notificar("Buzon de Preguntas - Error", f"No se pudo procesar {nombre}. Revisa la consola.")

    def on_created(self, event):
        if event.is_directory:
            return
        self._manejar(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        self._manejar(getattr(event, "dest_path", event.src_path))


def main() -> int:
    if not GEMINI_LOOK.exists():
        log(f"[ERROR] No existe {GEMINI_LOOK}.")
        return 1
    BUZON.mkdir(exist_ok=True)
    log(f"Vigilando: {BUZON}")
    log("Copia imagenes de tus apuntes o ejercicios en esa carpeta. Ctrl+C para salir.")
    handler = Handler()
    observer = Observer()
    observer.schedule(handler, str(BUZON), recursive=False)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        log("\nDeteniendo...")
        observer.stop()
    observer.join()
    return 0


if __name__ == "__main__":
    sys.exit(main())
