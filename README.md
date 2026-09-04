<div align="center">
  <img src="codigo/static/favicon.svg" width="96" height="96" alt="CrisDescarga Studio Logo" />
  <h1>CrisDescarga Studio</h1>
  <p><strong>Estación local de descarga, compresión y masterización de audio digital en alta fidelidad</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/FFmpeg-Audio_Engine-007808?style=flat-square&logo=ffmpeg&logoColor=white" alt="FFmpeg" />
    <img src="https://img.shields.io/badge/Audio-MP3_320k_%7C_FLAC_%7C_M4A-E50914?style=flat-square" alt="Audio Quality" />
    <img src="https://img.shields.io/badge/Sistemas-Windows_%7C_macOS_%7C_Linux-007ACC?style=flat-square" alt="Multiplataforma" />
    <img src="https://img.shields.io/badge/Brave-Auto--Detect-FB542B?style=flat-square&logo=brave&logoColor=white" alt="Brave Browser" />
  </p>
</div>

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ▄███████████▄    CRISDESCARGA STUDIO v2.1.0   ● EN EJECUCIÓN
  █████░▀██████    ────────────────────────────────────────────────────────
  █████░░░▀████    Servidor Local:   http://127.0.0.1:8000
  █████░░░▄████    Carpeta Música:   ./Musica
  █████░▄██████    Motor de Audio:   yt-dlp + FFmpeg Studio (320 kbps / FLAC)
  █████████████    Extensión Web:    Integración 1-Clic (Brave / Multiplataforma)
  ─▀▀▀▀▀▀▀▀▀▀▀─    Estado Sistema:   [ SERVICIO ACTIVO • ESCUCHANDO PETICIONES ]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

> **Descargador y conversor de audio de alta fidelidad para YouTube y YouTube Music.**  
> Diseñado para ejecutarse localmente, con interfaz web dedicada, terminal estilo Linux, extensión de navegador en 1-clic y portabilidad total (Windows, macOS y memorias USB).

---

## Guía de Inicio Rápido (Equipo recién clonado)

Si acabas de clonar este repositorio en un equipo nuevo o formateado, sigue estos pasos para iniciar el entorno en segundos:

### Prerrequisitos del Sistema

- **Windows:** Python 3.10 o superior ([python.org](https://www.python.org/downloads/)). Al instalar, marcar la casilla **`"Add python.exe to PATH"`**.

- **macOS:** Se recomienda instalar Python 3 y FFmpeg mediante Homebrew en una sola orden:
  ```bash
  brew install python ffmpeg
  ```

- **Linux (Debian / Ubuntu / Mint):** Instalar el intérprete, el gestor de entornos y el códec FFmpeg:

  ```bash
  sudo apt update && sudo apt install -y python3 python3-venv ffmpeg
  ```

  *(En Fedora:* *`sudo dnf install -y python3 ffmpeg`* *| En Arch:* *`sudo pacman -S python ffmpeg`)*

- *(Opcional pero recomendado en todos los sistemas)*: **Brave Browser**. Si Brave está instalado, el sistema lo detecta automáticamente en Windows, macOS o Linux y lo abre con la extensión cargada en un perfil aislado. Si no está disponible, abrirá el navegador predeterminado del sistema operativo (Chrome, Edge, Firefox, Safari, etc.).

---

### Opción A: Inicio en 1 Clic en Windows

No requiere instalar librerías manualmente ni configurar terminales. Los scripts de arranque automatizan todo el proceso:

1. **Clonar o descargar el repositorio:**
   ```bash
   git clone https://github.com/TU_USUARIO/CrisDescarga.git
   cd CrisDescarga
   ```
2. **Ejecutar cualquiera de los siguientes lanzadores:**
   - **`Cris-Descarga.exe`** (Lanzador compilado con icono de aplicación)
   - **`Cris-Descarga.bat`** (Script por lotes directo)
   - **`Iniciar-Aplicacion-web.bat`** (Lanzador con consola visible)
3. El asistente verifica o crea el entorno `.venv`, instala las librerías necesarias, muestra el banner ASCII y abre el navegador en `http://127.0.0.1:8000`.

---

### Opción B: Inicio en 1 Clic en macOS y Linux (`iniciar.sh`)

El repositorio incluye un script en Bash que replica la experiencia automática de Windows para entornos Unix:

1. **Clonar o descargar el repositorio:**
   ```bash
   git clone https://github.com/YeisonMunoz69/CrisDescarga.git
   cd CrisDescarga
   ```
2. **Dar permisos de ejecución y ejecutar:**
   ```bash
   chmod +x iniciar.sh
   ./iniciar.sh
   ```
3. El script comprueba la presencia de `python3` y `ffmpeg`, crea el entorno `.venv` si no existe, instala las dependencias de `requirements.txt` silenciosamente, lanza el servidor local y abre Brave o el navegador predeterminado.

---

### Opción C: Inicio Manual por Terminal (Desarrolladores / Multiplataforma)

Para desplegar y controlar el servicio paso a paso mediante consola:

```bash
# 1. Acceder al directorio del proyecto
cd CrisDescarga

# 2. Crear el entorno virtual
python3 -m venv .venv

# 3. Activar el entorno virtual
# En Windows (PowerShell / CMD):
.venv\Scripts\activate
# En Linux / macOS:
source .venv/bin/activate

# 4. Instalar dependencias
pip install -r codigo/requirements.txt

# 5. Iniciar el servidor local
python codigo/server.py

# (Alternativa) Modo consola interactivo puro sin servidor web:
python codigo/music_downloader.py
```

---

### Integración de la Extensión Web 1-Clic (YouTube y YouTube Music)

Permite enviar canciones a descargar directamente mientras navegas sin copiar y pegar enlaces manualmente:

1. Abre un navegador basado en Chromium (**Brave**, **Google Chrome**, **Microsoft Edge**, **Opera**).
2. Ingresa al gestor de extensiones según tu navegador:
   - Brave: `brave://extensions/`
   - Chrome: `chrome://extensions/`
   - Edge: `edge://extensions/`
3. Activa la casilla **"Modo de desarrollador"** (*Developer mode*) en la esquina superior derecha.
4. Haz clic en **"Cargar descomprimida"** (*Load unpacked*).
5. Selecciona la carpeta **`codigo/extension`** dentro del proyecto (también puedes ejecutar `instalar_extension.bat` para abrir la ubicación automáticamente).
6. Al reproducir cualquier canción en YouTube o YouTube Music, se mostrará el botón flotante **"Descargar Pista"** para guardar el audio en máxima fidelidad sin interrumpir la reproducción.

---

### Ubicación de los Archivos Descargados

Todos los archivos de audio procesados se guardan de forma predeterminada en:

```text
CrisDescarga/Musica/
```

Si se descarga una lista de reproducción (playlist), se genera automáticamente una subcarpeta con el nombre del álbum o lista para mantener la biblioteca organizada.

---

## Manifiesto y Visión: El "Por qué" de este proyecto

En la actualidad, el modelo de distribución de música se ha consolidado casi exclusivamente en torno a plataformas de suscripción mensual (Spotify, Apple Music, YouTube Music). Si bien ofrecen acceso a catálogos extensos, este modelo presenta limitaciones fundamentales:

- **Pérdida de propiedad:** El usuario no posee la música; arrienda el derecho a escucharla mientras pague mes a mes. Al suspender la suscripción, la biblioteca se vuelve inaccesible.
- **Dependencia de conectividad:** En zonas rurales, vuelos, carreteras sin cobertura, sótanos de entrenamiento o para evitar el consumo de datos móviles, el acceso queda condicionado a descargas dentro de formatos propietarios cifrados que no pueden transferirse.
- **Inestabilidad del catálogo:** Canciones, remezclas, versiones acústicas, directos o colaboraciones son retirados con frecuencia por vencimiento de licencias discográficas o disputas de derechos, desapareciendo sin aviso de las listas del usuario.
- **Riesgos de convertidores en línea:** Los sitios web convencionales de conversión a MP3 suelen estar plagados de publicidad invasiva, redirecciones maliciosas y software potencialmente dañino, además de aplicar compresiones deficientes (96 o 128 kbps) que degradan notoriamente la respuesta en frecuencia del audio.

### La alternativa: Soberanía de datos y calidad de estudio

**CrisDescarga** plantea una solución orientada al control local del usuario:

1. **Calidad de audio real:** La extracción y conversión se ejecutan localmente utilizando **yt-dlp** y **FFmpeg**. Permite obtener **MP3 a 320 kbps (tasa máxima constante)**, **M4A / AAC**, o formatos sin pérdida como **FLAC Lossless** y **WAV**.
2. **Metadatos completos:** Incrusta automáticamente carátulas de álbum en alta resolución, nombres de artista, títulos limpios (sin sufijos como *"Video Oficial"*, *"Audio 4K"*, etc.) y letras sincronizadas dentro del contenedor del archivo.
3. **Interoperabilidad:** Los archivos resultantes son estándar y universales. Pueden transferirse a memorias USB para el vehículo, tarjetas microSD para teléfonos móviles, o reproductores portátiles dedicados de alta fidelidad (FiiO, Walkman, iPod clásico, Hiby) sin restricciones de DRM.
4. **Privacidad y portabilidad:** Todo el pipeline opera en la máquina del usuario, sin intermediarios externos que almacenen historiales de búsqueda ni telemetría.

---

## Galería Visual y Flujo de Operación

El repositorio está configurado para mostrar las capturas de pantalla de ambos entornos operativos alojadas en `docs/screenshots/windows/` y `docs/screenshots/macos/`:

```text
CrisDescarga/
└── docs/
    └── screenshots/
        ├── windows/
        │   ├── 01-consola-banner.png
        │   ├── 02-consola-progreso.png
        │   ├── 03-interfaz-web.png
        │   ├── 04-extension-youtube.png
        │   └── 05-carpeta-musica.png
        └── macos/
            ├── 01-consola-banner.png
            ├── 02-consola-progreso.png
            ├── 03-interfaz-web.png
            ├── 04-extension-youtube.png
            └── 05-carpeta-musica.png
```

---

### 1. Banner de Inicio en Terminal

|                    Windows (PowerShell / Terminal)                   |                     macOS (Terminal / iTerm2)                    |
| :------------------------------------------------------------------: | :--------------------------------------------------------------: |
| ![Banner en Windows](docs/screenshots/windows/01-consola-banner.png) | ![Banner en macOS](docs/screenshots/macos/01-consola-banner.png) |

- **Detalle a capturar:** Ventana de terminal al arrancar el servicio con el logo ASCII en color rojo, el botón de reproducción y el estado `● EN EJECUCIÓN`.

---

### 2. Proceso de Descarga y Conversión en Consola

|                                  Windows                                 |                                 macOS                                |
| :----------------------------------------------------------------------: | :------------------------------------------------------------------: |
| ![Progreso en Windows](docs/screenshots/windows/02-consola-progreso.png) | ![Progreso en macOS](docs/screenshots/macos/02-consola-progreso.png) |

- **Detalle a capturar:** Terminal mostrando la barra de descarga al 100%, la compresión de audio con FFmpeg (MP3 320 kbps o FLAC) y la confirmación final de metadatos con el peso del archivo.

---

### 3. Panel de Control Web Local

|                      Windows (Brave / Chrome / Edge)                     |                    macOS (Brave / Safari / Chrome)                   |
| :----------------------------------------------------------------------: | :------------------------------------------------------------------: |
| ![Interfaz Web en Windows](docs/screenshots/windows/03-interfaz-web.png) | ![Interfaz Web en macOS](docs/screenshots/macos/03-interfaz-web.png) |

- **Detalle a capturar:** Interfaz web local en `http://127.0.0.1:8000` con el selector de calidad y la biblioteca de descargas recientes.

---

### 4. Extensión 1-Clic en YouTube / YouTube Music

|                                   Windows                                  |                                  macOS                                 |
| :------------------------------------------------------------------------: | :--------------------------------------------------------------------: |
| ![Extension en Windows](docs/screenshots/windows/04-extension-youtube.png) | ![Extension en macOS](docs/screenshots/macos/04-extension-youtube.png) |

- **Detalle a capturar:** Pestaña de YouTube o YouTube Music con el botón flotante **"Descargar Pista"** integrado directamente en la interfaz.

---

### 5. Biblioteca de Música Organizada

|                   Windows (Explorador de Archivos)                   |                          macOS (Finder)                          |
| :------------------------------------------------------------------: | :--------------------------------------------------------------: |
| ![Musica en Windows](docs/screenshots/windows/05-carpeta-musica.png) | ![Musica en macOS](docs/screenshots/macos/05-carpeta-musica.png) |

- **Detalle a capturar:** Carpeta `Musica/` en vista de iconos grandes o carátulas con los archivos de audio y sus portadas HD incrustadas.

---

## Estructura del Repositorio

```text
CrisDescarga/
├── README.md                  # Documentación principal del sistema
├── iniciar.sh                 # Lanzador automático para macOS y Linux
├── Cris-Descarga.exe          # Lanzador ejecutable con icono nativo (Windows)
├── Cris-Descarga.bat          # Lanzador principal por script por lotes (Windows)
├── Iniciar-Aplicacion-web.bat # Lanzador alternativo con consola visible (Windows)
├── Configurar-Equipo-Nuevo.bat# Asistente de configuración y reparación de entorno
├── instalar_extension.bat     # Asistente para carga de la extensión de navegador
├── Musica/                    # Directorio local de almacenamiento de canciones
├── docs/
│   └── screenshots/
│       ├── windows/           # Capturas de pantalla en entorno Windows
│       └── macos/             # Capturas de pantalla en entorno macOS
├── codigo/
│   ├── app.ico                # Icono de la aplicación
│   ├── server.py              # Backend FastAPI, SSE y servidor web local
│   ├── music_downloader.py    # Motor de descarga con yt-dlp y FFmpeg
│   ├── requirements.txt       # Dependencias de Python
│   ├── static/                # Frontend web local (HTML5, CSS3, JavaScript)
│   └── extension/             # Extensión web para Chrome / Brave / Edge
└── .venv/                     # Entorno virtual de Python (gestionado automáticamente)
```

---

## Especificaciones Técnicas

- **Manejo de Restricciones:** Implementa un resolvedor de pistas alternativas que busca versiones oficiales sin restricción de edad cuando la pista original presenta bloqueos por inicio de sesión.
- **Control de Duplicados:** Analiza la biblioteca local para evitar descargas redundantes del mismo tema.
- **Gestión de Listas de Reproducción:** Permite procesar álbumes y listas completas o descargar selecciones individuales.
- **Códecs Soportados:**
  - **MP3:** 320 kbps (CBR), 256 kbps, 192 kbps, 128 kbps.
  - **FLAC:** Audio sin pérdida (Lossless, compresión nivel 5).
  - **M4A / AAC:** Contenedor MP4 con códec AAC para ecosistemas Apple.
  - **WAV y OPUS:** Formatos para producción o transmisión eficiente.
- **Incrustación de Letras:** Consulta de metadatos de sincronización e inserción en etiquetas USLT/SYLT cuando estén disponibles.

---

## Licencia y Consideraciones Legales

Este software se distribuye con fines educativos y de archivo personal de contenidos a los que el usuario tiene acceso legítimo. Respeta los derechos de propiedad intelectual y los términos de servicio de las plataformas correspondientes.
