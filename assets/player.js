// Custom audio player. Without JavaScript the page keeps the native <audio controls>.
(() => {
  const fmt = (s) => {
    const t = Math.max(0, Math.floor(s || 0));
    return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
  };

  for (const root of document.querySelectorAll("[data-player]")) {
    const audio = root.querySelector("audio");
    const ui = root.querySelector(".player-ui");
    const play = ui.querySelector(".play");
    const seek = ui.querySelector(".seek");
    const current = ui.querySelector("[data-current]");
    const duration = ui.querySelector("[data-duration]");
    let dragging = false;

    audio.controls = false;
    ui.hidden = false;

    const paint = () => {
      const max = Number(seek.max) || 1;
      seek.style.setProperty("--p", `${(Number(seek.value) / max) * 100}%`);
    };

    const setDuration = () => {
      if (!Number.isFinite(audio.duration)) return;
      seek.max = audio.duration;
      duration.textContent = fmt(audio.duration);
      paint();
    };

    const syncState = () => {
      const playing = !audio.paused;
      root.classList.toggle("is-playing", playing);
      play.setAttribute("aria-label", playing ? "Pausa" : "Riproduci");
    };

    audio.addEventListener("loadedmetadata", setDuration);
    audio.addEventListener("durationchange", setDuration);
    audio.addEventListener("timeupdate", () => {
      if (dragging) return;
      seek.value = audio.currentTime;
      current.textContent = fmt(audio.currentTime);
      paint();
    });
    audio.addEventListener("play", syncState);
    audio.addEventListener("pause", syncState);
    audio.addEventListener("ended", syncState);

    play.addEventListener("click", () => {
      if (audio.paused) audio.play().catch(() => {});
      else audio.pause();
    });

    seek.addEventListener("input", () => {
      dragging = true;
      current.textContent = fmt(seek.value);
      paint();
    });
    seek.addEventListener("change", () => {
      audio.currentTime = Number(seek.value);
      dragging = false;
    });

    if (audio.readyState >= 1) setDuration();

    if ("mediaSession" in navigator && "MediaMetadata" in window) {
      audio.addEventListener("play", () => {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: root.dataset.title,
          artist: root.dataset.artist,
          artwork: [{ src: root.dataset.artwork, sizes: "1000x1000", type: "image/jpeg" }],
        });
      });
    }
  }

  // In-app browsers (Instagram, Facebook, TikTok…) often block downloads.
  if (/Instagram|FBAN|FBAV|FB_IAB|TikTok|musical_ly|BytedanceWebview|Snapchat|Line\//i.test(navigator.userAgent)) {
    for (const hint of document.querySelectorAll("[data-inapp-hint]")) hint.hidden = false;
  }
})();
