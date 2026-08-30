// Content Script para YouTube y YouTube Music (CrisDescarga)
(function () {
  let floatingBtn = null;
  let toastEl = null;

  function getCleanTrackUrl() {
    try {
      const url = new URL(window.location.href);
      const videoId = url.searchParams.get("v");
      if (!videoId) return null;

      // Aislamiento estricto: enlace limpio sin playlist ni índice
      if (url.hostname.includes("music.youtube.com")) {
        return `https://music.youtube.com/watch?v=${videoId}`;
      }
      return `https://www.youtube.com/watch?v=${videoId}`;
    } catch (e) {
      return null;
    }
  }

  function getTrackTitle() {
    // 1. YouTube Music title selector
    const ytmTitle = document.querySelector("ytmusic-player-bar .title, .ytmusic-player-bar .title, ytmusic-player-bar yt-formatted-string.title");
    if (ytmTitle && ytmTitle.textContent.trim()) return ytmTitle.textContent.trim();

    // 2. Regular YouTube title selector
    const ytTitle = document.querySelector("#title h1 yt-formatted-string, h1.ytd-watch-metadata yt-formatted-string, #container h1.title");
    if (ytTitle && ytTitle.textContent.trim()) return ytTitle.textContent.trim();

    return document.title.replace(" - YouTube", "").replace(" - YouTube Music", "").trim();
  }

  function showToast(message, type = "success") {
    if (!toastEl) {
      toastEl = document.createElement("div");
      toastEl.className = "crisdescarga-toast";
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = message;
    toastEl.className = `crisdescarga-toast show ${type}`;

    setTimeout(() => {
      if (toastEl) toastEl.classList.remove("show");
    }, 4500);
  }

  function createFloatingButton() {
    if (document.getElementById("crisdescarga-floating-btn")) {
      floatingBtn = document.getElementById("crisdescarga-floating-btn");
      return;
    }

    floatingBtn = document.createElement("div");
    floatingBtn.id = "crisdescarga-floating-btn";
    floatingBtn.className = "crisdescarga-floating-btn";
    floatingBtn.title = "Descargar pista actual a tu carpeta Musica (CrisDescarga)";
    floatingBtn.innerHTML = `
      <svg class="crisdescarga-btn-icon" viewBox="0 0 24 24" fill="none" stroke="#FC0133" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
        <polyline points="7 10 12 15 17 10"></polyline>
        <line x1="12" y1="15" x2="12" y2="3"></line>
      </svg>
      <span>Descargar Pista</span>
    `;

    floatingBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      const cleanUrl = getCleanTrackUrl();
      if (!cleanUrl) {
        showToast("No se detectó ninguna canción activa en reproducción.", "warning");
        return;
      }

      const title = getTrackTitle();
      const labelSpan = floatingBtn.querySelector("span");
      floatingBtn.style.opacity = "0.7";
      labelSpan.textContent = "Comprobando...";

      chrome.runtime.sendMessage(
        {
          action: "downloadSong",
          payload: {
            url: cleanUrl,
            title: title,
            check_duplicates: true,
            format: "mp3",
            quality: "320"
          }
        },
        (response) => {
          floatingBtn.style.opacity = "1";
          labelSpan.textContent = "Descargar Pista";

          if (!response) {
            showToast("No se pudo comunicar con CrisDescarga. Asegúrate de que el programa esté abierto.", "error");
            return;
          }

          if (response.success) {
            showToast(`Descargando en 320 kbps: ${title}`, "success");
          } else if (response.duplicate) {
            showToast(response.message, "warning");
          } else if (response.isOffline) {
            showToast(response.message, "error");
          } else {
            showToast(response.message, "error");
          }
        }
      );
    });

    document.body.appendChild(floatingBtn);
  }

  function checkPlayerPage() {
    const isWatch = window.location.href.includes("watch?") || window.location.href.includes("/watch");
    if (isWatch) {
      createFloatingButton();
      if (floatingBtn) floatingBtn.style.display = "inline-flex";
    } else {
      if (floatingBtn) floatingBtn.style.display = "none";
    }
  }

  // Eventos de Navegación SPA de YouTube y YouTube Music
  window.addEventListener("yt-navigate-finish", checkPlayerPage);
  window.addEventListener("ytmusic-player-bar-state-change", checkPlayerPage);
  window.addEventListener("yt-page-data-updated", checkPlayerPage);
  window.addEventListener("load", checkPlayerPage);
  document.addEventListener("DOMContentLoaded", checkPlayerPage);

  // Polling de respaldo
  setInterval(checkPlayerPage, 1200);
  checkPlayerPage();
})();
