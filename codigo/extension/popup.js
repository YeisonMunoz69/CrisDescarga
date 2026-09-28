// Popup Logic para CrisDescarga
document.addEventListener("DOMContentLoaded", async () => {
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  const trackTitle = document.getElementById("trackTitle");
  const btnDownload = document.getElementById("btnDownload");
  const checkDuplicates = document.getElementById("checkDuplicates");

  let activeUrl = null;
  let activeTitle = null;

  // 1. Comprobar salud del backend local
  try {
    chrome.runtime.sendMessage({ action: "checkHealth" }, (res) => {
      if (chrome.runtime.lastError) {
        statusDot.className = "status-dot offline";
        statusText.textContent = "Apagado";
        return;
      }
      if (res && res.isOnline) {
        statusDot.className = "status-dot online";
        statusText.textContent = "Conectado";
      } else {
        statusDot.className = "status-dot offline";
        statusText.textContent = "Apagado";
      }
    });
  } catch (e) {
    statusDot.className = "status-dot offline";
    statusText.textContent = "Apagado";
  }

  // 2. Obtener pestaña activa
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab && tab.url && (tab.url.includes("youtube.com/watch") || tab.url.includes("music.youtube.com/watch") || tab.url.includes("youtube.com/shorts/"))) {
      const urlObj = new URL(tab.url);
      let videoId = urlObj.searchParams.get("v");
      if (!videoId && urlObj.pathname.startsWith("/shorts/")) {
        videoId = urlObj.pathname.split("/")[2];
      }
      if (!videoId && urlObj.hostname.includes("youtu.be")) {
        videoId = urlObj.pathname.replace(/^\//, "");
      }

      if (videoId) {
        if (urlObj.hostname.includes("music.youtube.com")) {
          activeUrl = `https://music.youtube.com/watch?v=${videoId}`;
        } else {
          activeUrl = `https://www.youtube.com/watch?v=${videoId}`;
        }
        activeTitle = tab.title
          .replace(/^\(\d+\)\s*/, "")
          .replace(" - YouTube", "")
          .replace(" - YouTube Music", "")
          .trim();
        trackTitle.textContent = activeTitle;
        btnDownload.disabled = false;
      } else {
        trackTitle.textContent = "No estás en una canción activa.";
      }
    } else {
      trackTitle.textContent = "Abre una canción en YouTube o YouTube Music.";
    }
  } catch (e) {
    trackTitle.textContent = "No se pudo leer la pestaña activa.";
  }

  // 3. Clic en descargar
  btnDownload.addEventListener("click", () => {
    if (!activeUrl) return;

    btnDownload.disabled = true;
    btnDownload.textContent = "Enviando a CrisDescarga...";

    try {
      chrome.runtime.sendMessage(
        {
          action: "downloadSong",
          payload: {
            url: activeUrl,
            title: activeTitle,
            check_duplicates: checkDuplicates.checked,
            format: "mp3",
            quality: "320"
          }
        },
        (response) => {
          btnDownload.disabled = false;
          btnDownload.textContent = "Descargar Pista Actual (1 Clic)";

          if (chrome.runtime.lastError) {
            alert("Error de comunicación con la extensión. Por favor recarga el navegador.");
            return;
          }

          if (response && response.success) {
            btnDownload.textContent = "¡Descarga Iniciada!";
            setTimeout(() => window.close(), 1500);
          } else if (response && response.duplicate) {
            alert(response.message);
          } else if (response && response.isOffline) {
            alert(response.message);
          } else {
            alert(response?.message || "Error al iniciar descarga.");
          }
        }
      );
    } catch (err) {
      btnDownload.disabled = false;
      btnDownload.textContent = "Descargar Pista Actual (1 Clic)";
      alert("Error al conectar con la extensión.");
    }
  });
});
