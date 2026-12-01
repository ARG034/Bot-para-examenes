# Bot para exámenes (EX_preguntas)

Te ayuda a preparar exámenes. El bot vigila la carpeta `buzon_preguntas`: cuando metes ahí una captura de una pregunta o un ejercicio, la manda a Gemini y en unos segundos te muestra la respuesta en una notificación de Windows. Si Gemini no está disponible, puede usar Claude Code como respaldo (opcional).

> Es para estudiar y repasar tu propio material, no para usarlo durante un examen real.

## Lo que necesitas

- Windows 10 u 11
- Python 3.10 o más nuevo
- Una cuenta de Google, para la clave gratis de Gemini
- Opcional: Claude Code con tu cuenta de Claude, como respaldo

## Instalación paso a paso

### 1. Instala Python

1. Entra en https://www.python.org/downloads/ y pulsa **Download Python**.
2. Abre el instalador y, **antes de pulsar Install Now, marca la casilla "Add python.exe to PATH"**.
3. Para comprobarlo, pulsa `Win + R`, escribe `cmd`, pulsa Enter y escribe:
   ```
   python --version
   ```
   Debe salir algo como `Python 3.13.1`.

### 2. Consigue tu clave gratis de Gemini

1. Entra en https://aistudio.google.com/apikey con tu cuenta de Google.
2. Pulsa **Create API key** y copia la clave.

La clave es tuya y es personal: no la compartas ni la pegues dentro de los archivos del bot.

### 3. Guarda la clave en Windows

1. Pulsa `Win + R`, escribe `cmd` y pulsa Enter.
2. Escribe esto, cambiando `TU_CLAVE` por la clave que copiaste (deja las comillas):
   ```
   setx GEMINI_API_KEY "TU_CLAVE"
   ```
3. Debe salir un mensaje diciendo que se guardó (`CORRECTO` o `SUCCESS`). Cierra esa ventana.

La clave queda guardada en tu usuario de Windows, no en la carpeta del bot.

### 4. Descarga el bot

1. En la página del proyecto en GitHub, pulsa el botón verde **Code** → **Download ZIP**.
2. Haz clic derecho en el ZIP → **Extraer todo**.
3. Pon la carpeta donde quieras, por ejemplo en `Documentos`. Puedes cambiarle el nombre. Hazlo **antes** del paso 5.

Si alguien te pasó la carpeta directamente, sáltate los puntos 1 y 2.

### 5. Enciende el bot

Haz doble clic en **`EX_preguntas.bat`**.

- La primera vez instala lo que necesita (tarda 1–2 minutos).
- Cuando veas `Vigilando: ...\buzon_preguntas`, el bot está listo.

Para apagarlo, cierra la ventana o pulsa `Ctrl + C`.

## Cómo se usa

1. Haz una captura de la pregunta (por ejemplo con `Win + Shift + S`) y guárdala como imagen.
2. Guarda o copia la imagen (`.png`, `.jpg`, `.jpeg` o `.webp`) en la carpeta `buzon_preguntas`. Esta carpeta se crea sola la primera vez que enciendes el bot.
3. En unos segundos aparece una notificación con la respuesta. También se guarda en `respuestas.txt`.

## Opcional: Claude Code como respaldo

La clave gratis de Gemini permite unas 20 imágenes al día (es un límite de Google y puede cambiar). Cuando se acaban, el bot usa Claude Code si lo tienes instalado:

1. Instala Claude Code siguiendo https://claude.com/claude-code. Necesita un plan de Claude que lo incluya, por ejemplo Pro.
2. Abre `cmd`, escribe `claude` y entra con tu cuenta. Solo hace falta la primera vez.

Sin Claude Code, cuando se acabe la cuota verás una notificación de error hasta el día siguiente.

## Acceso directo en el escritorio

Haz clic derecho en `EX_preguntas.bat` → (en Windows 11, **Mostrar más opciones**) → **Enviar a** → **Escritorio (crear acceso directo)**.

Para que el bot arranque solo al encender el PC, pulsa `Win + R`, escribe `shell:startup` y pega ahí un acceso directo a `EX_preguntas.bat`.

## Problemas frecuentes

| Mensaje | Solución |
|---|---|
| `"python" no se reconoce...` o `Python was not found` | Reinstala Python marcando "Add python.exe to PATH" (paso 1). |
| `GEMINI_API_KEY not set` | Repite el paso 3 y vuelve a abrir el bot. |
| `Gemini error 429 ... (cuota diaria agotada)` | Se acabaron las imágenes gratis de hoy. Vuelve a funcionar al día siguiente (sobre las 9:00 en España). Pagar la app de Gemini (Plus o Pro) **no** sube este límite: es otro servicio. |
| `Gemini error 400` o `403` | La clave no es válida. Crea otra (paso 2) y guárdala otra vez (paso 3). |
| `[ERROR] Procesando ...: [WinError 2]` | Gemini falló y Claude Code no está instalado. Mira la sección "Opcional: Claude Code". |
| No aparecen notificaciones | Revisa que Windows no esté en "No molestar" (Configuración → Sistema → Notificaciones). |

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `EX_preguntas.bat` | Enciende el bot (y lo instala la primera vez). |
| `bot.py` | El bot. |
| `gemini_look.py` | Envía la imagen a Gemini. |
| `requirements.txt` | Lo que hay que instalar (lo usa `EX_preguntas.bat`). |
