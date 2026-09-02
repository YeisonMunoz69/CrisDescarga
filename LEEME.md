# 🎵 CrisDescarga — Reproductor y Descargador de Música Portable 1-Clic

Sistema completo y portable para descargar música de **YouTube** y **YouTube Music** en calidad de estudio (MP3 320 kbps) con carátulas incrustadas y metadatos limpios, tanto desde interfaz web como mediante extensión de navegador 1-clic.

---

## 🚀 ¿Cómo usar en este equipo?

1. **Ejecución normal:** Haz doble clic en **`Cris-Descarga.exe`** (o `Iniciar-Aplicacion-web.bat`).
2. Se abrirá automáticamente la aplicación en tu navegador predeterminado junto con la extensión temporal cargada.
3. Al navegar por YouTube o YouTube Music en cualquier canción, verás el botón flotante **"Descargar Pista"**. Al hacer clic, la canción se guardará inmediatamente en tu carpeta `Musica/`.

---

## 💻 ¿Cómo usar en otro computador o desde una Memoria USB?

Si copias la carpeta a otro computador (como el PC de un amigo o familiar) o la llevas en una memoria USB:

1. **Requisito único:** El computador debe tener instalado **Python 3** (disponible gratis en [python.org](https://www.python.org/downloads/) — asegurarse de marcar la casilla *"Add python.exe to PATH"*).
2. **Ejecución en 1 Clic:**
   - Simplemente abre **`Cris-Descarga.exe`** o ejecuta **`Configurar-Equipo-Nuevo.bat`**.
   - El sistema detectará automáticamente que está en un equipo nuevo, limpiará las rutas del PC anterior y creará el `.venv` correspondiente a ese computador instalando todas las librerías necesarias.
3. ¡Listo! Ya funcionará exactamente igual.

---

## 🧩 Instalar la Extensión de Navegador de forma Permanente

Si prefieres tener la extensión siempre instalada en tu navegador habitual (Chrome, Brave, Edge, Opera, etc.):

1. Abre tu navegador y ve a:
   - **Chrome / Brave:** `chrome://extensions/`
   - **Edge:** `edge://extensions/`
2. Activa el interruptor **"Modo de desarrollador"** (arriba a la derecha).
3. Haz clic en el botón **"Cargar descomprimida"** (Load unpacked).
4. Selecciona la carpeta **`codigo/extension`** de este proyecto.

---

## 📁 Estructura del Proyecto

```text
CrisDescarga/
├── Cris-Descarga.exe          # Lanzador nativo con icono de aplicación
├── Cris-Descarga.bat          # Lanzador por script por lotes
├── Iniciar-Aplicacion-web.bat # Lanzador alternativo con consola
├── Configurar-Equipo-Nuevo.bat# Recreador automático del entorno para otros PCs
├── Musica/                    # Carpeta donde se guardan las canciones descargadas
├── codigo/
│   ├── app.ico                # Icono oficial del programa
│   ├── server.py              # Backend FastAPI y servidor web local
│   ├── music_downloader.py    # Motor de descarga con yt-dlp y ffmpeg
│   ├── requirements.txt       # Lista de dependencias de Python
│   ├── static/                # Interfaz web local (HTML, CSS, JS)
│   └── extension/             # Extensión 1-clic para YouTube / YouTube Music
└── .venv/                     # Entorno virtual local de Python (auto-generado)
```

---

## 🛡️ Funcionalidades Clave

- **Auto-Fallback para Restricciones de Edad:** Descarga canciones con restricción de edad de forma automática obteniendo la pista de audio oficial sin bloqueos.
- **Detección Inteligente de Duplicados:** Evita descargar la misma canción dos veces analizando los nombres limpios.
- **Incrustación de Metadatos y Carátula:** Audio en MP3 a 320 kbps con carátula en alta definición y etiquetas ID3v2.
- **Portabilidad Total:** Adaptable a memorias USB y múltiples equipos.
