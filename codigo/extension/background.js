// Background Service Worker para CrisDescarga
const BACKEND_URL = "http://127.0.0.1:8000";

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
    const cookies = await getYouTubeCookies();
    if (cookies.length > 0) {
      await fetch(`${BACKEND_URL}/api/sync-cookies`, {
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
    const res = await fetch(`${BACKEND_URL}/api/library`, { method: "GET" });
    if (res.ok) {
      chrome.action.setBadgeText({ text: "ON" });
      chrome.action.setBadgeBackgroundColor({ color: "#22c55e" });
      syncCookiesWithBackend();
      return true;
    }
  } catch (e) {
    // Servidor apagado
  }
  chrome.action.setBadgeText({ text: "" });
  return false;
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

  if (request.action === "downloadSong") {
    handleDownload(request.payload).then((result) => {
      sendResponse(result);
    });
    return true;
  }
});

async function handleDownload(payload) {
  try {
    // 1. Si está activo check_duplicates, verificar primero
    if (payload.check_duplicates) {
      const dupRes = await fetch(`${BACKEND_URL}/api/check-duplicates`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ titles: [payload.title || payload.query] })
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
    }

    // 2. Extraer cookies automáticamente para saltar restricciones de edad
    const cookies = await getYouTubeCookies();

    // 3. Ejecutar descarga con destino en la raíz de Musica/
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

    const res = await fetch(`${BACKEND_URL}/api/download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(downloadPayload)
    });

    const data = await res.json();
    if (!res.ok) {
      return { success: false, message: data.detail || "Error al iniciar descarga." };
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
