/**
 * CrisDescarga — Lógica de Aplicación Frontend v2.1
 * Implementación en JavaScript puro (Vanilla JS) para descargas de audio de alta fidelidad.
 */

document.addEventListener("DOMContentLoaded", () => {
  // ========================================================================
  // Elementos del DOM
  // ========================================================================
  const downloadForm = document.getElementById("downloadForm");
  const queryInput = document.getElementById("queryInput");
  const btnSubmit = document.getElementById("btnSubmit");
  const btnSubmitText = document.getElementById("btnSubmitText");
  const btnSubmitIcon = document.getElementById("btnSubmitIcon");
  const btnWaveAnimation = document.getElementById("btnWaveAnimation");

  // Cabecera Fija & Estado
  const backendStatusPill = document.getElementById("backendStatusPill");
  const btnShutdownHeader = document.getElementById("btnShutdownHeader");

  // Modales
  const modalShutdown = document.getElementById("modalShutdown");
  const modalShutdownMsg = document.getElementById("modalShutdownMsg");
  const btnCancelShutdown = document.getElementById("btnCancelShutdown");
  const btnConfirmShutdown = document.getElementById("btnConfirmShutdown");

  const modalDuplicates = document.getElementById("modalDuplicates");
  const duplicatesListBox = document.getElementById("duplicatesListBox");
  const btnCancelDuplicateDownload = document.getElementById("btnCancelDuplicateDownload");
  const btnConfirmDuplicateDownload = document.getElementById("btnConfirmDuplicateDownload");

  // Grupos de Píldoras
  const formatPills = document.getElementById("formatPills");
  const qualityPills = document.getElementById("qualityPills");
  const qualityRow = document.getElementById("qualityRow");
  const folderPills = document.getElementById("folderPills");
  const customSubfolderBox = document.getElementById("customSubfolderBox");
  const customSubfolderInput = document.getElementById("customSubfolderInput");

  // Toggles de Opciones Avanzadas
  const checkDuplicatesToggle = document.getElementById("checkDuplicatesToggle");
  const cleanTitlesToggle = document.getElementById("cleanTitlesToggle");
  const embedArtToggle = document.getElementById("embedArtToggle");
  const toggleDuplicatesLabel = document.getElementById("toggleDuplicatesLabel");
  const toggleCleanTitlesLabel = document.getElementById("toggleCleanTitlesLabel");
  const toggleEmbedArtLabel = document.getElementById("toggleEmbedArtLabel");

  // Tarjeta de Previsualización y Selector de Playlist
  const previewCard = document.getElementById("previewCard");
  const previewThumb = document.getElementById("previewThumb");
  const previewBadge = document.getElementById("previewBadge");
  const previewTitle = document.getElementById("previewTitle");
  const previewMeta = document.getElementById("previewMeta");

  const playlistSelectorBox = document.getElementById("playlistSelectorBox");
  const playlistSelectionCount = document.getElementById("playlistSelectionCount");
  const btnSelectAllTracks = document.getElementById("btnSelectAllTracks");
  const btnDeselectAllTracks = document.getElementById("btnDeselectAllTracks");
  const playlistTracksContainer = document.getElementById("playlistTracksContainer");
  const btnPrevPage = document.getElementById("btnPrevPage");
  const btnNextPage = document.getElementById("btnNextPage");
  const paginationLabel = document.getElementById("paginationLabel");

  // Consola en Vivo
  const liveDeckSection = document.getElementById("liveDeckSection");
  const deckActiveCoverImg = document.getElementById("deckActiveCoverImg");
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  const deckCurrentTitle = document.getElementById("deckCurrentTitle");
  const deckSongCount = document.getElementById("deckSongCount");
  const deckPercentText = document.getElementById("deckPercentText");
  const progressFill = document.getElementById("progressFill");
  const deckSpeed = document.getElementById("deckSpeed");
  const deckEta = document.getElementById("deckEta");
  const deckPlaylistBadge = document.getElementById("deckPlaylistBadge");

  // Biblioteca y Acciones
  const libraryGrid = document.getElementById("libraryGrid");
  const libraryStats = document.getElementById("libraryStats");
  const btnRefreshLibrary = document.getElementById("btnRefreshLibrary");
  const btnOpenFolderHeader = document.getElementById("btnOpenFolderHeader");
  const btnOpenFolderFooter = document.getElementById("btnOpenFolderFooter");

  // Discos Holográficos Hero
  const heroCds = [
    document.getElementById("heroCd1"),
    document.getElementById("heroCd2"),
    document.getElementById("heroCd3"),
    document.getElementById("heroCd4"),
  ];

  // ========================================================================
  // Estado de la Aplicación
  // ========================================================================
  let isShuttingDown = false;
  const state = {
    format: "mp3",
    quality: "320",
    folderMode: "auto",
    customSubfolder: "",
    isDownloading: false,
    analyzedQuery: null,
    analyzedData: null,
    isAnalyzed: false,
    isPlaylist: false,
    playlistEntries: [],
    selectedIndices: new Set(),
    currentPage: 1,
    pageSize: 4,
    pendingDownloadPayload: null,
  };

  // Helper para formatear segundos a MM:SS
  function formatDuration(sec) {
    if (!sec || isNaN(sec)) return "";
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${s < 10 ? "0" : ""}${s}`;
  }

  // ========================================================================
  // Configuración de Toggles de Opciones Avanzadas
  // ========================================================================
  function setupToggle(checkbox, label) {
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) {
        label.classList.add("active");
      } else {
        label.classList.remove("active");
      }
    });
  }
  setupToggle(checkDuplicatesToggle, toggleDuplicatesLabel);
  setupToggle(cleanTitlesToggle, toggleCleanTitlesLabel);
  setupToggle(embedArtToggle, toggleEmbedArtLabel);

  // ========================================================================
  // Helper para Selección de Píldoras
  // ========================================================================
  function setupPillGroup(container, onSelect) {
    container.addEventListener("click", (e) => {
      const btn = e.target.closest(".pill-btn");
      if (!btn) return;
      
      container.querySelectorAll(".pill-btn").forEach((b) => b.classList.remove("pill-btn--active"));
      btn.classList.add("pill-btn--active");
      
      onSelect(btn.dataset.value);
    });
  }

  // Píldoras de Formato
  setupPillGroup(formatPills, (val) => {
    state.format = val;
    if (val === "flac" || val === "wav") {
      qualityRow.style.opacity = "0.35";
      qualityRow.style.pointerEvents = "none";
    } else {
      qualityRow.style.opacity = "1";
      qualityRow.style.pointerEvents = "auto";
    }
  });

  // Píldoras de Calidad
  setupPillGroup(qualityPills, (val) => {
    state.quality = val;
  });

  // Píldoras de Organización de Carpetas
  setupPillGroup(folderPills, (val) => {
    state.folderMode = val;
    if (val === "custom") {
      customSubfolderBox.classList.add("active");
      customSubfolderInput.focus();
    } else {
      customSubfolderBox.classList.remove("active");
    }
  });

  customSubfolderInput.addEventListener("input", (e) => {
    state.customSubfolder = e.target.value.trim();
  });

  // Resetear estado de análisis al cambiar el texto de búsqueda
  queryInput.addEventListener("input", () => {
    const text = queryInput.value.trim();
    if (text !== state.analyzedQuery) {
      state.isAnalyzed = false;
      setSubmitButtonMode("analizar");
    }
  });

  // ========================================================================
  // Modo del Botón Principal (Analizar vs Descargar con Onda de Audio)
  // ========================================================================
  function setSubmitButtonMode(mode, count = 1) {
    if (mode === "analizar") {
      btnSubmitText.textContent = "Analizar";
      btnSubmitIcon.style.display = "inline-block";
      btnSubmitIcon.innerHTML = `<circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line>`;
      if (btnWaveAnimation) btnWaveAnimation.classList.remove("active");
    } else if (mode === "analizando") {
      btnSubmitText.textContent = "Analizando...";
      btnSubmitIcon.style.display = "inline-block";
      btnSubmitIcon.innerHTML = `<path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"></path>`;
      if (btnWaveAnimation) btnWaveAnimation.classList.remove("active");
    } else if (mode === "descargar") {
      if (state.isPlaylist && count > 1) {
        btnSubmitText.textContent = `Descargar Selección (${count})`;
      } else {
        btnSubmitText.textContent = "Descargar Pista";
      }
      btnSubmitIcon.style.display = "none";
      if (btnWaveAnimation) btnWaveAnimation.classList.add("active");
    }
  }

  // ========================================================================
  // Envío del Formulario (Flujo de 2 Pasos)
  // ========================================================================
  downloadForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const query = queryInput.value.trim();
    if (!query || state.isDownloading) return;

    // Si aún no está analizado o la query cambió, primero analizar
    if (!state.isAnalyzed || query !== state.analyzedQuery) {
      await analyzeQuery(query);
    } else {
      // Ya analizado -> Proceder a verificar duplicados o descargar
      handleDownloadFlow(query);
    }
  });

  // Paso 1: Analizar Metadatos y Renderizar Selector
  async function analyzeQuery(query) {
    setSubmitButtonMode("analizando");
    btnSubmit.disabled = true;

    try {
      const res = await fetch("/api/info", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || "No se pudo analizar la URL o término.");
      }

      state.analyzedQuery = query;
      state.analyzedData = data;
      state.isAnalyzed = true;
      state.isPlaylist = data.is_playlist;
      state.playlistEntries = data.entries || [];

      // Renderizar datos de cabecera
      previewTitle.textContent = data.title;
      previewMeta.textContent = `${data.uploader || "YouTube"} • ${data.total_items} ${data.total_items > 1 ? "canciones" : "canción"}`;
      previewBadge.textContent = data.is_playlist ? `LISTA DE REPRODUCCIÓN (${data.total_items} PISTAS)` : "PISTA INDIVIDUAL";

      // Renderizar miniatura garantizada
      if (data.thumbnail) {
        previewThumb.src = data.thumbnail;
        previewThumb.style.display = "block";
      } else if (data.entries && data.entries.length > 0 && data.entries[0].thumbnail) {
        previewThumb.src = data.entries[0].thumbnail;
        previewThumb.style.display = "block";
      } else if (data.entries && data.entries.length > 0 && data.entries[0].id) {
        previewThumb.src = `https://i.ytimg.com/vi/${data.entries[0].id}/hqdefault.jpg`;
        previewThumb.style.display = "block";
      } else {
        previewThumb.src = "https://i.ytimg.com/vi/placeholder/hqdefault.jpg";
        previewThumb.style.display = "block";
      }

      previewCard.classList.add("visible");

      // Si es playlist real con más de 1 canción, configurar selección paginada de 12 en 12
      if (state.isPlaylist && state.playlistEntries.length > 1) {
        playlistSelectorBox.style.display = "block";
        state.selectedIndices = new Set(state.playlistEntries.map((_, i) => i + 1));
        state.currentPage = 1;
        renderPlaylistPage();
      } else {
        playlistSelectorBox.style.display = "none";
        state.selectedIndices = new Set([1]);
        state.isPlaylist = false;
      }

      setSubmitButtonMode("descargar", state.selectedIndices.size);
    } catch (err) {
      alert(`Aviso: ${err.message}`);
      setSubmitButtonMode("analizar");
    } finally {
      btnSubmit.disabled = false;
    }
  }

  // Paginación y Renderizado de Canciones de Playlist con Miniaturas
  function renderPlaylistPage() {
    const total = state.playlistEntries.length;
    const totalPages = Math.max(1, Math.ceil(total / state.pageSize));
    state.currentPage = Math.min(state.currentPage, totalPages);

    const startIndex = (state.currentPage - 1) * state.pageSize;
    const endIndex = Math.min(startIndex + state.pageSize, total);
    const currentSlice = state.playlistEntries.slice(startIndex, endIndex);

    playlistTracksContainer.innerHTML = "";
    currentSlice.forEach((item, idx) => {
      const realIndex = startIndex + idx + 1;
      const isChecked = state.selectedIndices.has(realIndex);
      const thumbUrl = item.thumbnail || (item.id ? `https://i.ytimg.com/vi/${item.id}/hqdefault.jpg` : "https://i.ytimg.com/vi/placeholder/hqdefault.jpg");
      const durStr = item.duration_seconds ? formatDuration(item.duration_seconds) : "";

      const card = document.createElement("div");
      card.className = `playlist-track-card ${isChecked ? "checked" : "unchecked"}`;
      card.innerHTML = `
        <div class="track-card-thumb-box">
          <img class="track-card-img" src="${thumbUrl}" alt="Portada" loading="lazy" onerror="this.src='https://i.ytimg.com/vi/placeholder/hqdefault.jpg'">
          <span class="track-card-idx">#${realIndex}</span>
          ${durStr ? `<span class="track-card-duration">${durStr}</span>` : ""}
        </div>
        <div class="track-card-body">
          <div class="track-card-title" title="${item.title}">${item.title}</div>
          <div class="track-card-uploader">${item.uploader || "YouTube"}</div>
        </div>
        <div class="track-card-action">
          <input type="checkbox" class="track-custom-checkbox" data-index="${realIndex}" ${isChecked ? "checked" : ""}>
        </div>
      `;

      card.addEventListener("click", (e) => {
        if (e.target.tagName !== "INPUT") {
          const cb = card.querySelector("input");
          cb.checked = !cb.checked;
          toggleTrackSelection(realIndex, cb.checked, card);
        }
      });

      const cb = card.querySelector("input");
      cb.addEventListener("change", (e) => {
        toggleTrackSelection(realIndex, e.target.checked, card);
      });

      playlistTracksContainer.appendChild(card);
    });

    // Actualizar barra de paginación
    paginationLabel.textContent = `Página ${state.currentPage} de ${totalPages} (${total} canciones)`;
    btnPrevPage.disabled = state.currentPage <= 1;
    btnNextPage.disabled = state.currentPage >= totalPages;

    updateSelectionCounters();
  }

  function toggleTrackSelection(index, isChecked, cardEl) {
    if (isChecked) {
      state.selectedIndices.add(index);
      cardEl.classList.remove("unchecked");
      cardEl.classList.add("checked");
    } else {
      state.selectedIndices.delete(index);
      cardEl.classList.remove("checked");
      cardEl.classList.add("unchecked");
    }
    updateSelectionCounters();
  }

  function updateSelectionCounters() {
    const total = state.playlistEntries.length;
    const count = state.selectedIndices.size;
    playlistSelectionCount.textContent = `${count} de ${total} canciones seleccionadas`;
    setSubmitButtonMode("descargar", count);
  }

  // Controles de Paginación
  btnPrevPage.addEventListener("click", () => {
    if (state.currentPage > 1) {
      state.currentPage--;
      renderPlaylistPage();
    }
  });

  btnNextPage.addEventListener("click", () => {
    const totalPages = Math.ceil(state.playlistEntries.length / state.pageSize);
    if (state.currentPage < totalPages) {
      state.currentPage++;
      renderPlaylistPage();
    }
  });

  btnSelectAllTracks.addEventListener("click", () => {
    state.selectedIndices = new Set(state.playlistEntries.map((_, i) => i + 1));
    renderPlaylistPage();
  });

  btnDeselectAllTracks.addEventListener("click", () => {
    state.selectedIndices.clear();
    renderPlaylistPage();
  });

  // ========================================================================
  // Paso 2: Verificación de Duplicados e Inicio de Descarga
  // ========================================================================
  async function handleDownloadFlow(query) {
    if (state.isPlaylist && state.selectedIndices.size === 0) {
      alert("Por favor selecciona al menos una canción de la lista para descargar.");
      return;
    }

    // Recopilar títulos a descargar
    let titlesToCheck = [];
    if (state.isPlaylist && state.playlistEntries.length > 0) {
      titlesToCheck = state.playlistEntries
        .filter((_, idx) => state.selectedIndices.has(idx + 1))
        .map((item) => item.title);
    } else if (state.analyzedData) {
      titlesToCheck = [state.analyzedData.title];
    } else {
      titlesToCheck = [query];
    }

    const payload = {
      query,
      format: state.format,
      quality: state.quality,
      playlist_mode: state.folderMode,
      custom_subfolder: state.customSubfolder || null,
      clean_titles: cleanTitlesToggle.checked,
      embed_thumbnail: embedArtToggle.checked,
      embed_metadata: true,
      selected_indices: state.isPlaylist ? Array.from(state.selectedIndices) : null,
    };

    // Si la opción de detectar duplicados está activa
    if (checkDuplicatesToggle.checked) {
      try {
        const dupRes = await fetch("/api/check-duplicates", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ titles: titlesToCheck }),
        });

        const dupData = await dupRes.json();
        if (dupData.has_duplicates && dupData.duplicates.length > 0) {
          state.pendingDownloadPayload = payload;
          showDuplicatesModal(dupData.duplicates);
          return;
        }
      } catch (err) {
        console.warn("No se pudo comprobar duplicados:", err);
      }
    }

    // Iniciar descarga directamente
    executeDownload(payload);
  }

  function showDuplicatesModal(duplicates) {
    duplicatesListBox.innerHTML = "";
    duplicates.forEach((d) => {
      const item = document.createElement("div");
      item.style.padding = "0.35rem 0";
      item.innerHTML = `<strong>• ${d.clean_title}</strong> <br><span style="color: var(--color-text-muted);">Ubicación: Musica/${d.existing_path}</span>`;
      duplicatesListBox.appendChild(item);
    });
    modalDuplicates.classList.add("active");
  }

  btnCancelDuplicateDownload.addEventListener("click", () => {
    modalDuplicates.classList.remove("active");
    state.pendingDownloadPayload = null;
  });

  btnConfirmDuplicateDownload.addEventListener("click", () => {
    modalDuplicates.classList.remove("active");
    if (state.pendingDownloadPayload) {
      executeDownload(state.pendingDownloadPayload);
      state.pendingDownloadPayload = null;
    }
  });

  function updateDeckCover(songTitle, currentItemIndex) {
    if (!deckActiveCoverImg) return;
    let coverUrl = null;
    if (state.isPlaylist && state.playlistEntries.length > 0) {
      // Buscar por coincidencia de título
      let found = state.playlistEntries.find((e) => e.title === songTitle || e.raw_title === songTitle);
      if (!found && currentItemIndex && state.playlistEntries[currentItemIndex - 1]) {
        found = state.playlistEntries[currentItemIndex - 1];
      }
      if (found) {
        coverUrl = found.thumbnail || (found.id ? `https://i.ytimg.com/vi/${found.id}/hqdefault.jpg` : null);
      }
    }
    if (!coverUrl && state.analyzedData) {
      coverUrl = state.analyzedData.thumbnail || (state.analyzedData.entries && state.analyzedData.entries[0]?.thumbnail);
    }
    if (coverUrl) {
      deckActiveCoverImg.src = coverUrl;
    }
  }

  async function executeDownload(payload) {
    state.isDownloading = true;
    btnSubmit.disabled = true;
    btnSubmit.style.opacity = "0.6";

    // Mostrar Consola en Vivo
    liveDeckSection.classList.add("active");
    statusDot.className = "status-dot";
    statusText.textContent = "INICIANDO";
    deckCurrentTitle.textContent = "Analizando y preparando la descarga...";
    progressFill.style.width = "0%";
    deckPercentText.textContent = "0%";
    deckSpeed.textContent = "0 KB/s";
    deckEta.textContent = "--:--";

    updateDeckCover(null, 1);

    heroCds.forEach((cd) => cd.classList.add("spinning"));

    try {
      const res = await fetch("/api/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || data.message || "Error al iniciar la descarga.");
      }
    } catch (err) {
      alert(`Aviso: ${err.message}`);
      resetDownloadState();
    }
  }

  // ========================================================================
  // Transmisión SSE en Tiempo Real
  // ========================================================================
  function initProgressStream() {
    const evtSource = new EventSource("/api/progress/stream");

    evtSource.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data);
        handleProgressEvent(data);
      } catch (err) {
        console.error("Error al procesar evento SSE:", err);
      }
    };

    evtSource.onerror = () => {};
  }

  function handleProgressEvent(data) {
    if (!data || !data.status) return;

    liveDeckSection.classList.add("active");

    const st = data.status.toLowerCase();

    // Actualizar portada activa
    if (data.song_title || data.current_item) {
      updateDeckCover(data.song_title, data.current_item);
    }

    if (st === "analizando" || st === "extracting") {
      statusText.textContent = "ANALIZANDO";
      deckCurrentTitle.textContent = data.song_title || "Consultando información en YouTube...";
    } else if (st === "iniciando" || st === "starting") {
      statusText.textContent = "DESCARGANDO";
      deckCurrentTitle.textContent = data.song_title;
      deckSongCount.textContent = `Pista ${data.current_item || 1} de ${data.total_items || 1}`;
      
      if (data.total_items > 1) {
        deckPlaylistBadge.style.display = "inline-block";
        deckPlaylistBadge.textContent = data.playlist_title || "LISTA DE REPRODUCCIÓN";
      }
    } else if (st === "descargando" || st === "downloading") {
      statusText.textContent = "DESCARGANDO";
      deckCurrentTitle.textContent = data.song_title;
      deckPercentText.textContent = data.percent_str || `${data.percent}%`;
      progressFill.style.width = `${Math.min(data.percent, 100)}%`;
      deckSpeed.textContent = data.speed_str || "N/A";
      deckEta.textContent = data.eta_str || "--:--";
      deckSongCount.textContent = `Pista ${data.current_item || 1} de ${data.total_items || 1}`;
    } else if (st === "procesando" || st === "converting") {
      statusText.textContent = "PROCESANDO AUDIO";
      progressFill.style.width = "100%";
      deckPercentText.textContent = "100%";
      deckCurrentTitle.textContent = `Extrayendo audio y carátula: ${data.song_title}`;
    } else if (st === "completado" || st === "completed" || (st === "finished" && data.current_item >= data.total_items)) {
      statusText.textContent = "COMPLETADO";
      statusDot.className = "status-dot completed";
      progressFill.style.width = "100%";
      deckPercentText.textContent = "100%";
      deckCurrentTitle.textContent = "¡Todas las pistas han sido descargadas con éxito!";
      resetDownloadState();
      loadLibrary();
    } else if (st === "error" || st === "failed") {
      statusText.textContent = "ERROR";
      statusDot.className = "status-dot error";
      deckCurrentTitle.textContent = data.error_message || "Ocurrió un error durante la descarga.";
      resetDownloadState();
    } else if (st === "apagado") {
      statusText.textContent = "APAGADO";
      statusDot.className = "status-dot error";
      deckCurrentTitle.textContent = "El servidor local se ha detenido.";
      resetDownloadState();
    }
  }

  function resetDownloadState() {
    state.isDownloading = false;
    btnSubmit.disabled = false;
    btnSubmit.style.opacity = "1";
    heroCds.forEach((cd) => cd.classList.remove("spinning"));
    setSubmitButtonMode("descargar", state.selectedIndices.size);
  }

  // ========================================================================
  // Apagado Seguro del Servidor
  // ========================================================================
  btnShutdownHeader.addEventListener("click", () => {
    if (state.isDownloading) {
      modalShutdownMsg.innerHTML = `
        <strong style="color:#ef4444;">Hay una descarga en progreso.</strong><br>
        Si apagas el servidor ahora, la descarga se cancelará inmediatamente y los archivos temporales incompletos se limpiarán automáticamente.
      `;
    } else {
      modalShutdownMsg.textContent = "Se detendrá el proceso de la aplicación en la consola y se cerrará la ventana.";
    }
    modalShutdown.classList.add("active");
  });

  btnCancelShutdown.addEventListener("click", () => {
    modalShutdown.classList.remove("active");
  });

  btnConfirmShutdown.addEventListener("click", async () => {
    isShuttingDown = true;
    btnConfirmShutdown.disabled = true;
    btnConfirmShutdown.textContent = "Apagando...";

    try {
      await fetch("/api/shutdown", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
    } catch (err) {
      // Si la conexión se cierra porque el servidor se apagó, continuar
    }

    modalShutdown.classList.remove("active");
    document.body.innerHTML = `
      <div style="min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; background: #0b0b0b; color: #fff; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; text-align: center; padding: 2rem;">
        <div style="margin-bottom: 1.25rem;">
          <svg fill="#FC0133" width="56" height="56" viewBox="-7.36 -7.36 46.72 46.72" version="1.1" xmlns="http://www.w3.org/2000/svg" stroke="#FC0133" stroke-width="1.952"><g id="SVGRepo_bgCarrier" stroke-width="0"></g><g id="SVGRepo_tracerCarrier" stroke-linecap="round" stroke-linejoin="round" stroke="#220202" stroke-width="3.648"><path d="M0 16q0 2.912 1.824 5.088t4.576 2.752q0.032 0 0.032-0.032v-0.064t0.032-0.032q0.544-1.344 1.344-2.176t2.208-1.184v-2.336q0-2.496 1.728-4.256t4.256-1.76 4.256 1.76 1.76 4.256v2.336q1.376 0.384 2.176 1.216t1.344 2.144l0.096 0.288h0.384q2.464 0 4.224-1.76t1.76-4.224v-2.016q0-2.464-1.76-4.224t-4.224-1.76q-0.096 0-0.32 0.032 0.32-1.152 0.32-2.048 0-3.296-2.368-5.632t-5.632-2.368q-2.88 0-5.056 1.824t-2.784 4.544q-1.152-0.352-2.176-0.352-3.296 0-5.664 2.336t-2.336 5.664v1.984zM10.016 25.824q-0.096 0.928 0.576 1.6l4 4q0.576 0.576 1.408 0.576t1.408-0.576l4-4q0.672-0.672 0.608-1.6-0.064-0.32-0.16-0.576-0.224-0.576-0.736-0.896t-1.12-0.352h-1.984v-5.984q0-0.832-0.608-1.408t-1.408-0.608-1.408 0.608-0.576 1.408v5.984h-2.016q-0.608 0-1.12 0.352t-0.736 0.896q-0.096 0.288-0.128 0.576z"></path></g><g id="SVGRepo_iconCarrier"><path d="M0 16q0 2.912 1.824 5.088t4.576 2.752q0.032 0 0.032-0.032v-0.064t0.032-0.032q0.544-1.344 1.344-2.176t2.208-1.184v-2.336q0-2.496 1.728-4.256t4.256-1.76 4.256 1.76 1.76 4.256v2.336q1.376 0.384 2.176 1.216t1.344 2.144l0.096 0.288h0.384q2.464 0 4.224-1.76t1.76-4.224v-2.016q0-2.464-1.76-4.224t-4.224-1.76q-0.096 0-0.32 0.032 0.32-1.152 0.32-2.048 0-3.296-2.368-5.632t-5.632-2.368q-2.88 0-5.056 1.824t-2.784 4.544q-1.152-0.352-2.176-0.352-3.296 0-5.664 2.336t-2.336 5.664v1.984zM10.016 25.824q-0.096 0.928 0.576 1.6l4 4q0.576 0.576 1.408 0.576t1.408-0.576l4-4q0.672-0.672 0.608-1.6-0.064-0.32-0.16-0.576-0.224-0.576-0.736-0.896t-1.12-0.352h-1.984v-5.984q0-0.832-0.608-1.408t-1.408-0.608-1.408 0.608-0.576 1.408v5.984h-2.016q-0.608 0-1.12 0.352t-0.736 0.896q-0.096 0.288-0.128 0.576z"></path></g></svg>
        </div>
        <h1 style="font-size: 1.5rem; margin-bottom: 0.5rem; font-weight: 600;">CrisDescarga ha sido detenido</h1>
        <p style="color: #888; font-size: 0.9rem; max-width: 400px;">El servidor se detuvo de forma segura y los archivos temporales han sido limpiados. Puedes cerrar esta pestaña.</p>
      </div>
    `;
    setTimeout(() => {
      window.close();
    }, 1000);
  });

  // ========================================================================
  // Explorador de Biblioteca Local
  // ========================================================================
  async function loadLibrary() {
    try {
      const res = await fetch("/api/library");
      if (!res.ok) return;

      const data = await res.json();
      libraryStats.textContent = `${data.total_files} archivo${data.total_files === 1 ? "" : "s"} • ${data.total_size_mb} MB`;

      libraryGrid.innerHTML = "";
      if (data.items.length === 0) {
        libraryGrid.innerHTML = `
          <div style="grid-column: 1/-1; text-align: center; padding: 2.5rem; color: var(--color-text-muted); font-size: var(--font-size-sm);">
            No hay canciones descargadas aún. Ingresa un enlace arriba para comenzar tu colección.
          </div>
        `;
        return;
      }

      data.items.forEach((item) => {
        const card = document.createElement("div");
        card.className = "track-card";
        card.innerHTML = `
          <div style="min-width: 0; flex: 1;">
            <div class="track-name" title="${item.name}">${item.name}</div>
            <div class="track-sub">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align: middle; margin-right: 3px;"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path></svg>
              ${item.folder} • ${item.size_mb} MB
            </div>
          </div>
          <span class="track-pill-format">${item.ext}</span>
        `;
        libraryGrid.appendChild(card);
      });
    } catch (err) {
      console.error("Error al cargar la biblioteca:", err);
    }
  }

  // ========================================================================
  // Apertura de Carpetas Locales
  // ========================================================================
  async function openFolder(subfolder = null) {
    try {
      await fetch("/api/open-folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ subfolder }),
      });
    } catch (err) {
      console.error("No se pudo abrir la carpeta:", err);
    }
  }

  btnOpenFolderHeader.addEventListener("click", () => openFolder());
  btnOpenFolderFooter.addEventListener("click", () => openFolder());
  btnRefreshLibrary.addEventListener("click", loadLibrary);

  // ========================================================================
  // Inicialización
  // ========================================================================
  initProgressStream();
  loadLibrary();
  // ========================================================================
  // Protección contra Cierre Accidental de la Pestaña
  // ========================================================================
  window.addEventListener("beforeunload", (e) => {
    if (isShuttingDown) return;
    e.preventDefault();
    const msg = "¡NO olvides apagar el programa!";
    e.returnValue = msg;
    return msg;
  });
});
