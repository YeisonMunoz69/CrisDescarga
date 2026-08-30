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
  chrome.runtime.sendMessage({ action: "checkHealth" }, (res) => {
    if (res && res.isOnline) {
      statusDot.className = "status-dot online";
      statusText.textContent = "Conectado";
    } else {
      statusDot.className = "status-dot offline";
      statusText.textContent = "Apagado";
    }
  });

  // 2. Obtener pestaña activa
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab && tab.url && (tab.url.includes("youtube.com/watch") || tab.url.includes("music.youtube.com/watch"))) {
    const urlObj = new URL(tab.url);
    const videoId = urlObj.searchParams.get("v");
    if (videoId) {
      if (urlObj.hostname.includes("music.youtube.com")) {
        activeUrl = `https://music.youtube.com/watch?v=${videoId}`;
      } else {
        activeUrl = `https://www.youtube.com/watch?v=${videoId}`;
      }
      activeTitle = tab.title.replace(" - YouTube", "").replace(" - YouTube Music", "").trim();
      trackTitle.textContent = activeTitle;
      btnDownload.disabled = false;
    } else {
      trackTitle.textContent = "No estás en una canción activa.";
    }
  } else {
    trackTitle.textContent = "Abre una canción en YouTube o YouTube Music.";
  }

  // 3. Clic en descargar
  btnDownload.addEventListener("click", () => {
    if (!activeUrl) return;

    btnDownload.disabled = true;
    btnDownload.textContent = "Enviando a CrisDescarga...";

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
  });
});
