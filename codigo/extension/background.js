// Background Service Worker para CrisDescarga
const CANDIDATE_PORTS = [8000, 8001, 8002, 8003, 8004, 8005, 8006, 8007, 8008, 8009, 8010];
let activeBackendUrl = null;

// Descubrir dinámicamente el puerto en el que CrisDescarga está corriendo
async function getBackendUrl() {
  if (activeBackendUrl) {
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 600);
      const test = await fetch(`${activeBackendUrl}/api/status`, { signal: controller.signal });
      clearTimeout(timeoutId);
      if (test.ok) {
        const data = await test.json();
        if (data && data.dependencies_ok !== undefined) {
          return activeBackendUrl;
        }
      }
    } catch (e) {
      activeBackendUrl = null;
    }
  }

  // Escanear puertos candidatos para encontrar la instancia real de CrisDescarga
  for (const port of CANDIDATE_PORTS) {
    const candidate = `http://127.0.0.1:${port}`;
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 600);
      const res = await fetch(`${candidate}/api/status`, { signal: controller.signal });
      clearTimeout(timeoutId);
      if (res.ok) {
        const data = await res.json();
        // Verificar que la respuesta sea de CrisDescarga y no de otro servicio (ej: Docker Desktop)
        if (data && data.dependencies_ok !== undefined) {
          activeBackendUrl = candidate;
          return candidate;
        }
      }
    } catch (e) {
      // Puerto cerrado o sin respuesta
    }
  }

  return activeBackendUrl || "http://127.0.0.1:8000";
}

// Extraer cookies de sesión de YouTube y Google para omitir restricciones de edad automáticamente
async function getYouTubeCookies() {
  try {
    const ytCookies = await chrome.cookies.getAll({ domain: "youtube.com" });
    const googleCookies = await chrome.cookies.getAll({ domain: "google.com" });
    const seen = new Set();
    const result = [];

    for (const c of [...ytCookies, ...googleCookies]) {
      const key = `${c.domain}|${c.path}|${c.name}`;
      if (!seen.has(key)) {
        seen.add(key);
        result.push({
          domain: c.domain,
          path: c.path,
          secure: c.secure,
          expirationDate: c.expirationDate || 2147483647,
          name: c.name,
          value: c.value
        });
      }
    }
    return result;
  } catch (e) {
    return [];
  }
}

// Sincronizar cookies con el backend de forma silenciosa
async function syncCookiesWithBackend() {
  try {
    const backendUrl = await getBackendUrl();
    const cookies = await getYouTubeCookies();
    if (cookies.length > 0) {
      await fetch(`${backendUrl}/api/sync-cookies`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cookies })
      });
    }
  } catch (e) {
    // Backend offline o error silencioso
  }
}

// Verificar periódicamente si el servidor local está activo
async function checkBackendHealth() {
  try {
    const backendUrl = await getBackendUrl();
    const res = await fetch(`${backendUrl}/api/status`, { method: "GET" });
    if (res.ok) {
      const data = await res.json();
      if (data && data.dependencies_ok !== undefined) {
        chrome.action.setBadgeText({ text: "ON" });
        chrome.action.setBadgeBackgroundColor({ color: "#22c55e" });
        syncCookiesWithBackend();
        return true;
      }
    }
  } catch (e) {
    // Servidor apagado
  }
  chrome.action.setBadgeText({ text: "" });
  return false;
}

async function getBackendStatus() {
  try {
    const backendUrl = await getBackendUrl();
    const res = await fetch(`${backendUrl}/api/status`, { method: "GET" });
    if (!res.ok) return { ok: false };
    const data = await res.json();
    if (data && data.dependencies_ok !== undefined) {
      return {
        ok: true,
        isDownloading: Boolean(data.is_downloading),
        dependenciesOk: Boolean(data.dependencies_ok),
        lastEvent: data.last_event || null
      };
    }
  } catch (e) {
    // Backend offline
  }
  return { ok: false };
}

chrome.runtime.onInstalled.addListener(() => {
  checkBackendHealth();
});

chrome.runtime.onStartup.addListener(() => {
  checkBackendHealth();
});

// Mensajería entre Content Script / Popup y Backend
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "checkHealth") {
    checkBackendHealth().then((isOnline) => {
      sendResponse({ isOnline });
    });
    return true;
  }

  if (request.action === "getStatus") {
    getBackendStatus().then((status) => {
      sendResponse(status);
    });
    return true;
  }

  if (request.action === "downloadSong") {
    handleDownload(request.payload).then((result) => {
      sendResponse(result);
    });
    return true;
  }
});

async function handleDownload(payload) {
  try {
    const backendUrl = await getBackendUrl();

    // 1. Verificar si CrisDescarga está activo en el puerto
    const healthCheck = await fetch(`${backendUrl}/api/status`, { method: "GET" }).catch(() => null);
    if (!healthCheck || !healthCheck.ok) {
      return {
        success: false,
        isOffline: true,
        message: "CrisDescarga no está activo. Abre la aplicación antes de descargar."
      };
    }
    const healthData = await healthCheck.json().catch(() => ({}));
    if (healthData.dependencies_ok === undefined) {
      return {
        success: false,
        isOffline: true,
        message: "No se pudo conectar con CrisDescarga (puerto en conflicto con otro servicio)."
      };
    }
    if (healthData.dependencies_ok === false) {
      return {
        success: false,
        message: "Faltan dependencias en CrisDescarga (yt-dlp-ejs o FFmpeg). Revisa la consola del servidor."
      };
    }

    // 2. Si está activo check_duplicates, verificar primero
    if (payload.check_duplicates) {
      try {
        const dupRes = await fetch(`${backendUrl}/api/check-duplicates`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ titles: [payload.title || payload.url] })
        });
        if (dupRes.ok) {
          const dupData = await dupRes.json();
          if (dupData.has_duplicates && dupData.duplicates.length > 0) {
            return {
              success: false,
              duplicate: true,
              message: `Esta canción ya existe en tu carpeta Musica (${dupData.duplicates[0].clean_title})`
            };
          }
        }
      } catch (dupErr) {
        console.warn("[CrisDescarga] Verificación de duplicados omitida por fallo de red:", dupErr);
      }
    }

    // 3. Extraer cookies automáticamente para saltar restricciones de edad
    const cookies = await getYouTubeCookies();

    // 4. Ejecutar descarga con destino en la raíz de Musica/
    const downloadPayload = {
      query: payload.url,
      format: payload.format || "mp3",
      quality: payload.quality || "320",
      playlist_mode: "root", // Siempre en la raíz de Musica/
      custom_subfolder: null,
      clean_titles: true,
      embed_thumbnail: true,
      embed_metadata: true,
      selected_indices: null,
      cookies: cookies.length > 0 ? cookies : null
    };

    const res = await fetch(`${backendUrl}/api/download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(downloadPayload)
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      return { success: false, message: data.detail || data.message || "Error al iniciar descarga." };
    }

    return { success: true, message: "¡Descarga iniciada en tu biblioteca local!" };
  } catch (err) {
    return {
      success: false,
      isOffline: true,
      message: "CrisDescarga no está activo. Abre la aplicación antes de descargar."
    };
  }
}
