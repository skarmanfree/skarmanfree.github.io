// Audio player for one or more versions of a song ([data-track] items).
// Without JavaScript the page keeps the native <audio controls> on the first version.
(() => {
  const fmt = (s) => {
    const t = Math.max(0, Math.floor(Number(s) || 0));
    return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}`;
  };

  for (const root of document.querySelectorAll("[data-player]")) {
    const audio = root.querySelector("audio");
    const ui = root.querySelector(".player-ui");
    const play = ui.querySelector(".play");
    const seek = ui.querySelector(".seek");
    const current = ui.querySelector("[data-current]");
    const duration = ui.querySelector("[data-duration]");
    const now = ui.querySelector("[data-now]");
    const tracks = [...root.querySelectorAll("[data-track]")];
    let active = tracks.find((t) => t.classList.contains("is-active")) || tracks[0];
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
      for (const track of tracks) {
        const button = track.querySelector(".track-play");
        const pause = playing && track === active;
        button.setAttribute("aria-label", `${pause ? "Pausa" : "Ascolta"} ${track.dataset.title}`);
      }
    };

    const select = (track) => {
      if (!track || track === active) return;
      active.classList.remove("is-active");
      active.removeAttribute("aria-current");
      active = track;
      active.classList.add("is-active");
      active.setAttribute("aria-current", "true");
      audio.src = track.dataset.src;
      now.textContent = track.dataset.title;
      seek.max = track.dataset.duration;
      seek.value = 0;
      current.textContent = "0:00";
      duration.textContent = fmt(track.dataset.duration);
      paint();
    };

    const start = () => audio.play().catch(() => {});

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

    play.addEventListener("click", () => (audio.paused ? start() : audio.pause()));

    for (const track of tracks) {
      track.querySelector(".track-play").addEventListener("click", () => {
        if (track === active && !audio.paused) {
          audio.pause();
          return;
        }
        select(track);
        start();
      });
    }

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
          title: active ? active.dataset.title : root.dataset.title,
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
