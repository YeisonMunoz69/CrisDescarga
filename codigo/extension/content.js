// Content Script inyectado en YouTube y YouTube Music
(function () {
  let floatingBtn = null;
  let toastEl = null;

  function getCleanTrackUrl() {
    const url = new URL(window.location.href);
    const videoId = url.searchParams.get("v");
    if (!videoId) return null;

    // Aislamiento estricto: enlace limpio sin playlist ni índice
    if (url.hostname.includes("music.youtube.com")) {
      return `https://music.youtube.com/watch?v=${videoId}`;
    }
    return `https://www.youtube.com/watch?v=${videoId}`;
  }

  function getTrackTitle() {
    // YouTube Music title selector
    const ytmTitle = document.querySelector("ytmusic-player-bar .title, .ytmusic-player-bar .title");
    if (ytmTitle && ytmTitle.textContent.trim()) return ytmTitle.textContent.trim();

    // Regular YouTube title selector
    const ytTitle = document.querySelector("#title h1 yt-formatted-string, h1.ytd-watch-metadata yt-formatted-string");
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
    if (floatingBtn) return;

    floatingBtn = document.createElement("div");
    floatingBtn.className = "crisdescarga-floating-btn";
    floatingBtn.title = "Descargar pista actual a tu carpeta Musica (CrisDescarga)";
    floatingBtn.innerHTML = `
      <svg class="crisdescarga-btn-icon" viewBox="0 0 24 24" fill="none" stroke="#FC0133" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
        <polyline points="7 10 12 15 17 10"></polyline>
        <line x1="12" y1="15" x2="12" y2="3"></line>
      </svg>
      <span>Descargar Pista</span>
    `;

    floatingBtn.addEventListener("click", async () => {
      const cleanUrl = getCleanTrackUrl();
      if (!cleanUrl) {
        showToast("No se detectó ninguna canción activa.", "warning");
        return;
      }

      const title = getTrackTitle();
      floatingBtn.style.opacity = "0.7";
      floatingBtn.querySelector("span").textContent = "Enviando...";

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
          floatingBtn.querySelector("span").textContent = "Descargar Pista";

          if (!response) {
            showToast("No se pudo comunicar con la extensión.", "error");
            return;
          }

          if (response.success) {
            showToast(`Descargando: ${title}`, "success");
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

  // Comprobar periódicamente si estamos en una página de reproducción
  function checkPlayerPage() {
    const isWatch = window.location.pathname.includes("/watch");
    if (isWatch) {
      createFloatingButton();
      if (floatingBtn) floatingBtn.style.display = "inline-flex";
    } else {
      if (floatingBtn) floatingBtn.style.display = "none";
    }
  }

  setInterval(checkPlayerPage, 1500);
  checkPlayerPage();
})();
