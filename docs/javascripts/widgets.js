(() => {
  "use strict";
  if (window.teaWidgets) return;
  window.teaWidgets = true;
  const root = new URL("../", document.currentScript.src);
  const url = (path) => new URL(path, root).href;
  const read = (key, fallback, storage = localStorage) => {
    try { return JSON.parse(storage.getItem(key)) ?? fallback; } catch { return fallback; }
  };
  const save = (key, value, storage = localStorage) => {
    try { storage.setItem(key, JSON.stringify(value)); return true; } catch { return false; }
  };
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const imagePath = "assets/characters/";
  let theme = document.documentElement.dataset.teaTheme || "day";
  const tools = make("div", "tea-tools");
  tools.setAttribute("aria-label", "主题与背景音乐");
  const themeButton = make("button", "tea-icon-button tea-theme-button");
  themeButton.type = "button";
  const themeImage = new Image();
  themeImage.alt = "";
  const themeBadge = make("span", "tea-icon-badge");
  const themeIcon = make("span", "tea-control-icon");
  themeIcon.setAttribute("aria-hidden", "true");
  themeIcon.append(themeImage, themeBadge);
  const themeLabel = make("span", "tea-control-label");
  themeButton.append(themeIcon, themeLabel);
  const playButton = make("button", "tea-icon-button tea-music-button");
  playButton.type = "button";
  const avatar = make("span", "music-avatar");
  avatar.setAttribute("aria-hidden", "true");
  avatar.dataset.character = String(Math.floor(Math.random() * 5));
  const playBadge = make("span", "tea-icon-badge", "▶");
  const playIcon = make("span", "tea-control-icon");
  playIcon.setAttribute("aria-hidden", "true");
  playIcon.append(avatar, playBadge);
  const playLabel = make("span", "tea-control-label", "播放 BGM");
  playButton.append(playIcon, playLabel);
  const listButton = make("button", "tea-list-button", "☷");
  listButton.type = "button";
  listButton.setAttribute("aria-label", "打开歌曲目录");
  listButton.setAttribute("aria-expanded", "false");
  listButton.setAttribute("aria-controls", "tea-music-panel");
  tools.append(themeButton, playButton, listButton);

  const panel = make("section", "tea-music-panel");
  panel.id = "tea-music-panel";
  panel.hidden = true;
  panel.setAttribute("aria-label", "歌曲目录");
  const heading = make("div", "music-panel-heading");
  const close = make("button", "tea-text-button", "关闭 ×");
  close.type = "button";
  close.setAttribute("aria-label", "关闭歌曲目录");
  heading.append(make("strong", "", "放课后点歌台"), close);
  const nowPlaying = make("p", "music-now-playing", "正在读取曲库…");
  const musicStatus = make("p", "music-status");
  musicStatus.setAttribute("role", "status");
  const playlistPicker = make("label", "music-playlist-picker", "选择歌单");
  const playlistSelect = make("select", "music-playlist-select");
  playlistSelect.setAttribute("aria-label", "选择歌单");
  playlistSelect.disabled = true;
  playlistPicker.append(playlistSelect);
  const trackList = make("div", "music-track-list");
  const playerControls = make("div", "music-player-controls");
  const randomButton = make("button", "tea-text-button", "随机下一首 ↻");
  randomButton.type = "button";
  const volumeLabel = make("label", "", "音量");
  const volume = make("input");
  volume.type = "range";
  volume.min = "0";
  volume.max = "1";
  volume.step = "0.05";
  volume.value = String(read("tea-volume", 0.4));
  volume.setAttribute("aria-label", "背景音乐音量");
  volumeLabel.append(volume);
  playerControls.append(randomButton, volumeLabel);
  panel.append(heading, playlistPicker, nowPlaying, musicStatus, trackList, playerControls,
    make("p", "music-footnote", "当前歌单每轮随机不重复 · 首次播放请点击 ▶"));
  const audio = new Audio();
  audio.id = "tea-bgm";
  audio.preload = "metadata";
  audio.volume = Math.max(0, Math.min(1, Number(volume.value) || 0));
  document.body.append(panel, audio);
  let petRhythm;

  function applyTheme(value) {
    theme = value;
    document.documentElement.dataset.teaTheme = theme;
    document.body.dataset.mdColorScheme = theme === "night" ? "slate" : "default";
    themeImage.src = url(`${imagePath}theme-${theme}.png${theme === "night" ? "?v=pajamas-242" : ""}`);
    themeBadge.textContent = theme === "day" ? "☀" : "☾";
    const automatic = window.teaThemeClock?.mode === "system";
    themeLabel.textContent = automatic ? "跟随系统" : theme === "day" ? "白天模式" : "夜间模式";
    themeButton.setAttribute("aria-label", automatic ? (theme === "day" ? "切换到夜晚主题" : "切换到白天主题") : "恢复跟随系统主题");
    themeButton.title = automatic
      ? `正在跟随系统的${theme === "day" ? "浅色" : "深色"}设置；点击手动切换到${theme === "day" ? "夜间" : "白天"}。`
      : "当前为手动选择；点击恢复跟随系统的浅色或深色设置。";
    const frame = document.querySelector("iframe.giscus-frame");
    frame?.contentWindow?.postMessage({ giscus: { setConfig: { theme: theme === "night" ? "dark" : "light" } } }, "https://giscus.app");
  }
  themeButton.addEventListener("click", () => {
    const next = theme === "day" ? "night" : "day";
    if (window.teaThemeClock) {
      if (window.teaThemeClock.mode === "system") window.teaThemeClock.setManualTheme(next);
      else window.teaThemeClock.useSystemTheme();
    }
    else applyTheme(next);
  });
  window.addEventListener("tea-theme-change", (event) => applyTheme(event.detail));
  if (window.teaThemeClock) theme = window.teaThemeClock.theme;
  applyTheme(theme);

  let panelOpener = listButton;
  function openPanel(open, opener = listButton) {
    panel.hidden = !open;
    listButton.setAttribute("aria-expanded", String(open));
    document.querySelectorAll("[data-home-playlist]").forEach(button => button.setAttribute("aria-expanded", String(open)));
    if (open) panelOpener = opener;
    if (open) close.focus();
  }
  function dismissPanel() {
    openPanel(false);
    if (panelOpener.isConnected) panelOpener.focus({preventScroll: true});
  }
  listButton.addEventListener("click", () => openPanel(panel.hidden));
  close.addEventListener("click", dismissPanel);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) dismissPanel();
  });
  document.addEventListener("click", (event) => {
    const source = event.target.closest("[data-home-playlist]");
    if (source) { openPanel(panel.hidden, source); return; }
    if (!panel.hidden && !panel.contains(event.target) && !tools.contains(event.target)) openPanel(false);
  });

  let tracks = [];
  let playlists = [];
  let activePlaylist = null;
  let shuffle;
  let current = -1;
  const playHistory = [];
  const localPreview = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  let previewSeek, previewObjectUrl;
  function releasePreviewTrack() {
    previewSeek?.controller.abort();
    previewSeek = null;
    if (previewObjectUrl) URL.revokeObjectURL(previewObjectUrl);
    previewObjectUrl = null;
  }
  async function seekTo(seconds) {
    if (!Number.isFinite(seconds) || !Number.isFinite(audio.duration)) return;
    seconds = Math.max(0, Math.min(seconds, audio.duration - 0.1));
    // MkDocs serves MP3 files without byte ranges. Read the current file into a
    // seekable local URL on demand. Published playback keeps native streaming.
    if (!localPreview || previewObjectUrl || (audio.seekable.length && audio.seekable.end(0) >= seconds)) {
      audio.currentTime = seconds;
      return;
    }
    if (previewSeek) { previewSeek.seconds = seconds; return; }
    const job = {seconds, controller: new AbortController()};
    previewSeek = job;
    try {
      const response = await fetch(audio.src, {signal: job.controller.signal});
      if (!response.ok) throw new Error();
      const file = await response.blob();
      if (previewSeek !== job) return;
      const playing = !audio.paused;
      previewObjectUrl = URL.createObjectURL(file);
      audio.src = previewObjectUrl;
      audio.addEventListener("loadedmetadata", () => {
        audio.currentTime = job.seconds;
        previewSeek = null;
      }, {once: true, signal: job.controller.signal});
      audio.load();
      if (playing) void play();
    } catch {
      if (previewSeek !== job) return;
      previewSeek = null;
      musicStatus.textContent = "本机读取歌曲失败，请稍后再拖动进度条。";
    }
  }
  let attempted = new Set();
  const resume = read("tea-bgm-session", null, sessionStorage);
  function rememberMusic() {
    if (current < 0) return;
    save("tea-bgm-session", {id: tracks[current].id, playlist: activePlaylist?.id, time: audio.currentTime,
      playing: !audio.paused, volume: audio.volume}, sessionStorage);
  }
  function syncPlayer() {
    playBadge.textContent = audio.paused ? "▶" : "Ⅱ";
    playLabel.textContent = audio.paused ? "播放 BGM" : "暂停 BGM";
    playButton.setAttribute("aria-label", audio.paused ? "播放背景音乐" : "暂停背景音乐");
    playButton.setAttribute("aria-pressed", String(!audio.paused));
    playButton.title = `${audio.paused ? "播放" : "暂停"}：${tracks[current]?.title || "背景音乐"}`;
    tools.classList.toggle("is-playing", !audio.paused);
    for (const [index, button] of [...trackList.children].entries()) {
      button.classList.toggle("is-current", index === current);
      button.setAttribute("aria-pressed", String(index === current));
    }
    if (current >= 0) {
      const track = tracks[current];
      nowPlaying.textContent = `${audio.paused ? "已选" : "正在播放"} · ${activePlaylist?.title || ""} · ${track.title}${track.artist ? " · " + track.artist : ""}`;
    }
    syncPagePlayer();
  }
  async function play() {
    try {
      void petRhythm?.prepare();
      await audio.play();
      musicStatus.textContent = "";
      attempted.clear();
    } catch (error) {
      if (error.name === "AbortError") return;
      musicStatus.textContent = error.name === "NotAllowedError"
        ? "已在当前歌单随机选好歌曲，点击 ▶ 开始播放。"
        : "这首歌暂时无法播放，请重新点击播放或选择其他歌曲。";
    }
    syncPlayer();
  }
  function selectTrack(index, autoplay = true, seek = 0, keepHistory = true) {
    if (!tracks.length) return;
    releasePreviewTrack();
    if (keepHistory && current >= 0 && current !== index) {
      playHistory.push(current);
      if (playHistory.length > 100) playHistory.shift();
    }
    current = index;
    shuffle.consume(tracks[current].id);
    save(`tea-shuffle-${activePlaylist.id}`, shuffle.snapshot());
    audio.src = url(tracks[current].src);
    const selectedId = tracks[current].id;
    if (seek > 0) audio.addEventListener("loadedmetadata", () => {
      if (tracks[current]?.id === selectedId && Number.isFinite(audio.duration)) {
        void seekTo(seek);
      }
    }, {once: true});
    audio.load();
    syncPlayer();
    rememberMusic();
    if (autoplay) void play();
  }
  function randomTrack(autoplay = true) {
    if (!tracks.length) return;
    const nextId = shuffle.next(tracks[current]?.id);
    selectTrack(tracks.findIndex((track) => track.id === nextId), autoplay);
  }
  function activatePlaylist(playlist, autoplay = false, restore = null) {
    audio.pause();
    activePlaylist = playlist;
    playHistory.length = 0;
    tracks = playlist.tracks;
    shuffle = new window.TeaMusicShuffle(tracks.map((track) => track.id), read(`tea-shuffle-${playlist.id}`, null));
    current = -1;
    attempted.clear();
    musicStatus.textContent = "";
    playlistSelect.value = playlist.id;
    save("tea-playlist", playlist.id);
    trackList.replaceChildren();
    playButton.disabled = randomButton.disabled = !tracks.length;
    if (!tracks.length) {
      releasePreviewTrack();
      audio.removeAttribute("src");
      audio.load();
      nowPlaying.textContent = `${playlist.title} · 还没有歌曲`;
      syncPlayer();
      return;
    }
    tracks.forEach((track, index) => {
      const button = make("button", "music-track", `${String(track.number ?? index + 1).padStart(2, "0")}  ${track.title}${track.artist ? " · " + track.artist : ""}`);
      button.type = "button";
      button.addEventListener("click", () => { attempted.clear(); selectTrack(index); });
      trackList.append(button);
    });
    const restoredIndex = restore ? tracks.findIndex((track) => track.id === restore.id) : -1;
    if (restoredIndex >= 0) selectTrack(restoredIndex, restore.playing, restore.time);
    else randomTrack(autoplay);
  }
  playlistSelect.addEventListener("change", () => {
    const playlist = playlists.find((item) => item.id === playlistSelect.value);
    if (playlist) activatePlaylist(playlist, !audio.paused);
  });
  playButton.disabled = true;
  randomButton.disabled = true;
  syncPlayer();
  playButton.addEventListener("click", () => {
    if (audio.paused) void play(); else audio.pause();
  });
  randomButton.addEventListener("click", () => randomTrack());
  // The title, room and profile all control the persistent player in the header.
  function syncPagePlayer() {
    const player = document.querySelector(".home-player, .about-hero");
    if (!player) return;
    const track = tracks[current];
    const profile = player.classList.contains("about-hero");
    const label = player.querySelector(".player-title");
    const artist = profile && track && (track.artist || activePlaylist?.title);
    label.textContent = artist ? artist + " · " + track.title : track?.title || "歌曲目录";
    label.title = track ? label.textContent + " · 打开歌曲目录" : "打开歌曲目录";
    player.dataset.playing = String(!audio.paused && (!profile || audio.readyState >= 3));
    const play = player.querySelector("[data-play]");
    play.title = audio.paused ? "播放背景音乐" : "暂停背景音乐";
    play.setAttribute("aria-label", play.title);
    for (const button of player.querySelectorAll("[data-play], [data-next], [data-prev]")) {
      button.disabled = !track;
    }
    if (!profile) syncProgress(player);
  }
  function syncProgress(player) {
    const seek = player.querySelector(".player-seek");
    seek.disabled = !Number.isFinite(audio.duration) || !audio.duration;
    const percent = seek.disabled ? 0 : (previewSeek?.seconds ?? audio.currentTime) / audio.duration;
    seek.value = String(Math.round(percent * 1000));
    seek.style.setProperty("--elapsed", (percent * 100) + "%");
  }
  function mountPagePlayer() {
    const player = document.querySelector(".home-player, .about-hero");
    if (!player) { petRhythm?.setMeter(null); return; }
    const bars = player.querySelectorAll(".player-bands i");
    const limits = [2, 5, 12, 24, 48, 96, 190, 350];
    petRhythm?.setMeter(spectrum => {
      bars.forEach((bar, index) => {
        let peak = -90;
        if (spectrum) {
          for (let i = limits[index]; i < limits[index + 1]; i++) peak = Math.max(peak, spectrum[i]);
        }
        bar.style.transform = "scaleY(" + Math.max(.12, Math.min(1, (peak + 79) / 58)) + ")";
      });
    });
    syncPagePlayer();
    if (player.dataset.mounted) return;
    player.dataset.mounted = "true";
    player.querySelector("[data-play]").addEventListener("click", () => playButton.click());
    if (player.classList.contains("about-hero")) return;
    player.querySelector("[data-next]").addEventListener("click", () => randomTrack());
    player.querySelector("[data-prev]").addEventListener("click", () => {
      if (tracks.length) selectTrack(playHistory.pop() ?? (current + tracks.length - 1) % tracks.length, true, 0, false);
    });
    player.querySelector(".player-seek").addEventListener("input", event => {
      void seekTo(Number(event.target.value) / 1000 * audio.duration);
      syncProgress(player);
    });
  }
  for (const name of ["timeupdate", "durationchange", "loadedmetadata", "emptied"]) {
    audio.addEventListener(name, () => {
      const player = document.querySelector(".home-player");
      if (player) syncProgress(player);
    });
  }
  volume.addEventListener("input", () => {
    audio.volume = Number(volume.value);
    save("tea-volume", audio.volume);
  });
  audio.addEventListener("play", () => { syncPlayer(); rememberMusic(); });
  audio.addEventListener("pause", () => { syncPlayer(); rememberMusic(); });
  audio.addEventListener("ended", () => randomTrack());
  audio.addEventListener("error", () => {
    if (!tracks.length || !audio.error) return;
    attempted.add(current);
    if (attempted.size < tracks.length) {
      const next = tracks.findIndex((_, index) => !attempted.has(index));
      selectTrack(next);
    } else {
      musicStatus.textContent = "当前歌单暂时无法播放，请选择另一个歌单或稍后重试。";
      openPanel(true);
    }
  });
  window.addEventListener("pagehide", rememberMusic);
  let lastSaved = 0;
  audio.addEventListener("timeupdate", () => {
    if (Date.now() - lastSaved > 3000) { rememberMusic(); lastSaved = Date.now(); }
  });
  fetch(url("assets/music/playlist.json")).then((response) => {
    if (!response.ok) throw new Error();
    return response.json();
  }).then((data) => {
    playlists = Array.isArray(data.playlists) && data.playlists.length
      ? data.playlists : [{id: "k-on", title: "轻音少女", tracks: data.tracks || []}];
    playlists.forEach((playlist) => {
      const option = make("option", "", `${playlist.title} · ${playlist.tracks.length} 首`);
      option.value = playlist.id;
      playlistSelect.append(option);
    });
    playlistSelect.disabled = false;
    const savedId = resume?.playlist || read("tea-playlist", "k-on");
    const playlist = playlists.find((item) => item.id === savedId)
      || playlists.find((item) => item.tracks.length) || playlists[0];
    activatePlaylist(playlist, true, resume);
  }).catch(() => {
    nowPlaying.textContent = "暂时无法读取歌曲目录";
    musicStatus.textContent = "请刷新重试，或重新启动预览更新曲库。";
  });

  // A single companion is visible at a time; all nine source figures are selectable.
  const petNames = window.TeaCompanion.cast.map(actor => actor.name);
  const pet = make("div", "course-pet");
  pet.id = "course-pet";
  pet.hidden = true;
  const petImage = new Image();
  petImage.draggable = false;
  petImage.alt = "";
  pet.tabIndex = 0;
  pet.setAttribute("role", "button");
  const figure = make("span", "pet-figure");
  const beatLayer = make("span", "pet-beat");
  beatLayer.append(petImage);
  figure.append(beatLayer);
  pet.append(figure);
  document.body.append(pet);
  let followBgm = read("tea-pet-follow-bgm", true) !== false;
  const companion = window.TeaCompanion.attach({
    pet, figure, beatLayer, make, url, read, save,
    onRest: resting => petRhythm?.setResting(resting)
  });
  petRhythm = window.TeaMusicRhythm?.attach(audio, pet, beatLayer, { enabled: followBgm, onBeat: companion.beat });
  // Move only the artwork: the draggable container keeps its position and hit area.
  audio.addEventListener("playing", () => {
    syncPagePlayer();
    pet.classList.add("is-playing");
    if (followBgm) companion.track(tracks[current]);
  });
  for (const event of ["pause", "ended", "waiting", "emptied", "error"]) {
    audio.addEventListener(event, () => {
      syncPagePlayer();
      pet.classList.remove("is-playing");
      if (event !== "waiting") companion.stopMusic();
    });
  }
  const backToTop = make("button", "tea-back-to-top", "↑ 回到顶部");
  backToTop.type = "button";
  backToTop.hidden = true;
  document.body.append(backToTop);
  function positionBackToTop() {
    if (backToTop.hidden) return;
    const viewportWidth = document.documentElement.clientWidth;
    const margin = Math.max(10, Math.min(24, viewportWidth * 0.04));
    const width = backToTop.offsetWidth, height = backToTop.offsetHeight;
    let x = viewportWidth - width - margin, y = innerHeight - height - margin;
    if (!pet.hidden) {
      const rect = pet.getBoundingClientRect();
      const gap = Math.max(16, rect.width * 0.1 + 6);
      const overlaps = (left, top) => left < rect.right + gap && left + width > rect.left - gap
        && top < rect.bottom + gap && top + height > rect.top - gap;
      if (overlaps(x, y)) {
        const candidates = [[rect.left - width - gap, y], [x, rect.top - height - gap],
          [rect.right + gap, y]];
        const headerBottom = document.querySelector(".md-header")?.getBoundingClientRect().bottom || 48;
        const candidate = candidates.find(([left, top]) => left >= margin && left + width <= viewportWidth - margin
          && top >= headerBottom + 8 && top + height <= innerHeight - margin && !overlaps(left, top));
        if (candidate) [x, y] = candidate;
      }
    }
    backToTop.style.right = `${Math.max(8, viewportWidth - x - width)}px`;
    backToTop.style.bottom = `${Math.max(8, innerHeight - y - height)}px`;
  }
  let topFrame = 0;
  function updateBackToTop() {
    topFrame = 0;
    backToTop.hidden = window.scrollY < 160;
    positionBackToTop();
  }
  function scheduleBackToTop() {
    if (!topFrame) topFrame = requestAnimationFrame(updateBackToTop);
  }
  backToTop.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  });
  window.addEventListener("scroll", scheduleBackToTop, { passive: true });
  window.addEventListener("resize", scheduleBackToTop);
  new MutationObserver(scheduleBackToTop).observe(pet, { attributes: true, attributeFilter: ["hidden"] });
  let petIndex = Math.trunc(Math.max(0, Math.min(petNames.length - 1, Number(read("tea-pet-character", 0)) || 0)));
  let drag = null;
  function updatePet() {
    petImage.src = url(`${imagePath}pet-${150 + petIndex}.png`);
    pet.title = `${petNames[petIndex]} · 轻点摸头或叫醒，按住拖动`;
    pet.setAttribute("aria-label", pet.title + "，也可用回车键互动、方向键移动");
    companion.select(petIndex);
  }
  petImage.addEventListener("load", companion.position);
  updatePet();
  function positionPet(x, y) {
    const top = (document.querySelector(".md-header")?.getBoundingClientRect().bottom || 48) + 8;
    x = Math.max(4, Math.min(x, document.documentElement.clientWidth - pet.offsetWidth - 4));
    y = Math.max(top, Math.min(y, innerHeight - pet.offsetHeight - 4));
    pet.style.left = `${x}px`;
    pet.style.top = `${y}px`;
    pet.style.right = "auto";
    pet.style.bottom = "auto";
    positionBackToTop();
    companion.position();
  }
  pet.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 || !event.isPrimary || drag) return;
    const rect = pet.getBoundingClientRect();
    drag = {id: event.pointerId, dx: event.clientX - rect.left, dy: event.clientY - rect.top,
      x: event.clientX, y: event.clientY, moved: false};
    pet.setPointerCapture(event.pointerId);
  });
  pet.addEventListener("pointermove", (event) => {
    if (drag?.id !== event.pointerId) return;
    if (!drag.moved && Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 6) return;
    drag.moved = true;
    pet.classList.add("is-dragging");
    positionPet(event.clientX - drag.dx, event.clientY - drag.dy);
  });
  const finishDrag = event => {
    if (drag?.id !== event.pointerId) return;
    if (event.type === "pointerup" && !drag.moved) companion.tap();
    drag = null;
    pet.classList.remove("is-dragging");
  };
  pet.addEventListener("pointerup", finishDrag);
  pet.addEventListener("pointercancel", finishDrag);
  pet.addEventListener("lostpointercapture", finishDrag);
  pet.addEventListener("click", event => { if (event.detail === 0) companion.tap(); });
  pet.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      if (!event.repeat) companion.tap();
      return;
    }
    const movement = {ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, -12], ArrowDown: [0, 12]}[event.key];
    if (movement) {
      event.preventDefault();
      const rect = pet.getBoundingClientRect();
      positionPet(rect.left + movement[0], rect.top + movement[1]);
    }
  });
  window.addEventListener("resize", () => {
    if (!pet.hidden && pet.style.left) {
      const rect = pet.getBoundingClientRect();
      positionPet(rect.left, rect.top);
    }
  });

  // A narrow screen has no spare margin for the illustration. Readers can
  // opt in there too. A manual choice survives instant navigation and reloads.
  let showPet = read("tea-pet-visible", null);
  const roomForPet = matchMedia("(min-width: 76.25em)");
  let petEvents;
  function setupCourse() {
    petEvents?.abort();
    const coursePath = new URL("course/", root).pathname;
    const inCourse = location.pathname === coursePath.slice(0, -1) || location.pathname.startsWith(coursePath);
    pet.hidden = !inCourse || !(showPet ?? roomForPet.matches);
    const title = document.querySelector(".md-content__inner h1");
    companion.activate(title?.textContent.trim() || "");
    if (!inCourse) return;
    petEvents = new AbortController();
    const { signal } = petEvents;
    if (!pet.hidden && pet.style.left) {
      const rect = pet.getBoundingClientRect();
      positionPet(rect.left, rect.top);
    }
    document.querySelector(".course-buddy")?.remove();
    const buddy = make("div", "course-buddy");
    const portrait = make("button", "pet-portrait");
    portrait.type = "button";
    const frame = make("span", "pet-face");
    const face = new Image();
    face.alt = "";
    frame.append(face);
    portrait.append(frame);
    function updatePortrait() {
      const [x, y] = window.TeaCompanion.cast[petIndex].eyes;
      face.src = petImage.src;
      face.style.transform = `translate(-${x}%, -${y}%)`;
      portrait.title = (pet.hidden ? "叫出桌宠" : "收起桌宠") + " · " + petNames[petIndex];
      portrait.setAttribute("aria-label", portrait.title);
      portrait.setAttribute("aria-controls", "course-pet");
      portrait.setAttribute("aria-expanded", String(!pet.hidden));
    }
    const settings = make("details", "course-companion");
    const summary = make("summary", "", "桌宠陪读");
    summary.title = "选择陪读角色、互动或收起桌宠";
    const controls = make("div", "course-pet-settings");
    const label = make("label", "", "陪读角色 ");
    const select = make("select");
    select.setAttribute("aria-label", "选择陪读角色");
    petNames.forEach((name, index) => {
      const option = make("option", "", name);
      option.value = String(index);
      select.append(option);
    });
    select.value = String(petIndex);
    select.addEventListener("change", () => {
      petIndex = Number(select.value);
      save("tea-pet-character", petIndex);
      updatePet();
      updatePortrait();
      if (!pet.hidden) companion.tryAction("talk");
    });
    const commands = companion.controls();
    const toggle = make("button", "tea-text-button", "收起桌宠");
    toggle.type = "button";
    function displayPet() {
      pet.hidden = !(showPet ?? roomForPet.matches);
      updatePortrait();
      toggle.textContent = pet.hidden ? "显示桌宠" : "收起桌宠";
      commands.hidden = pet.hidden;
      if (!pet.hidden && pet.style.left) {
        const rect = pet.getBoundingClientRect();
        positionPet(rect.left, rect.top);
      }
      companion.update();
      scheduleBackToTop();
    }
    function togglePet() {
      showPet = pet.hidden;
      save("tea-pet-visible", showPet);
      displayPet();
    }
    toggle.addEventListener("click", togglePet);
    portrait.addEventListener("click", togglePet);
    roomForPet.addEventListener("change", displayPet, {signal});
    const rhythmToggle = make("button", "tea-text-button tea-pet-rhythm-toggle");
    rhythmToggle.type = "button";
    function updateRhythmToggle() {
      rhythmToggle.textContent = followBgm ? "关闭 BGM 跟随" : "开启 BGM 跟随";
      rhythmToggle.setAttribute("aria-pressed", String(followBgm));
      rhythmToggle.title = followBgm ? "关闭音乐跟拍、音符和歌名提示" : "恢复音乐跟拍、音符和歌名提示";
    }
    rhythmToggle.addEventListener("click", () => {
      followBgm = !followBgm;
      save("tea-pet-follow-bgm", followBgm);
      petRhythm?.setEnabled(followBgm);
      if (!followBgm) companion.stopMusic();
      updateRhythmToggle();
    });
    updateRhythmToggle();
    label.append(select);
    controls.append(label, toggle, commands, rhythmToggle, make("span", "pet-tip", "轻点摸头 · 按住拖动"));
    settings.append(summary, controls);
    settings.addEventListener("keydown", event => {
      if (event.key === "Escape" && !event.target.closest(".pet-commands")) {
        settings.open = false;
        summary.focus();
      }
    });
    document.addEventListener("pointerdown", event => {
      if (settings.open && !settings.contains(event.target)) settings.open = false;
    }, {signal, passive: true});
    settings.addEventListener("focusout", event => {
      if (event.relatedTarget && !settings.contains(event.relatedTarget)) settings.open = false;
    });
    buddy.append(portrait, settings);
    document.querySelector(".course-heading")?.append(buddy);
    displayPet();
  }

  function setupLocalGuestbook(container) {
    const list = container.querySelector("#guestbook-messages");
    const status = container.querySelector("#guestbook-status");
    const form = container.querySelector("#guestbook-form");
    const key = "tea-guestbook-local-v1";
    const stored = read(key, []);
    let messages = Array.isArray(stored) ? stored.filter((item) => typeof item?.name === "string" && typeof item?.message === "string") : [];
    container.querySelector("#guestbook-local").hidden = false;
    function render() {
      list.replaceChildren();
      if (!messages.length) list.append(make("p", "guestbook-empty", "还没有本机留言，来留第一句话吧。"));
      for (const item of messages) {
        const article = make("article", "guestbook-message");
        const date = new Date(item.date);
        article.append(make("strong", "", item.name), make("time", "", Number.isNaN(date.getTime()) ? "" : date.toLocaleString("zh-CN")), make("p", "", item.message));
        list.append(article);
      }
    }
    render();
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const name = form.elements.name.value.trim();
      const message = form.elements.message.value.trim();
      if (!name || !message) { status.textContent = "昵称和留言都要填写文字哦。"; return; }
      const updated = [{name: name.slice(0, 30), message: message.slice(0, 1000), date: new Date().toISOString()}, ...messages].slice(0, 100);
      if (!save(key, updated)) { status.textContent = "浏览器无法保存留言，请先复制文字备份。"; return; }
      messages = updated;
      form.elements.message.value = "";
      render();
      status.textContent = "已保存在当前浏览器，其他访客不可见。";
    });
    container.querySelector("#guestbook-export").addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(messages, null, 2)], {type: "application/json"});
      const href = URL.createObjectURL(blob);
      const anchor = make("a");
      anchor.href = href;
      anchor.download = "茶会本机留言备份.json";
      anchor.click();
      setTimeout(() => URL.revokeObjectURL(href), 1000);
    });
  }

  async function setupGuestbook() {
    const container = document.getElementById("guestbook");
    if (!container) return;
    const notice = container.querySelector("#guestbook-notice");
    try {
      const response = await fetch(url("assets/giscus.json"));
      if (!response.ok) throw new Error();
      const config = await response.json();
      if (!container.isConnected) return;
      const configured = config.repo && config.repoId && config.category && config.categoryId;
      if (!configured) {
        if (["localhost", "127.0.0.1", "[::1]"].includes(location.hostname)) {
          notice.textContent = "本机预览模式 · 留言仅保存在当前浏览器，不会公开或自动同步。最多保留最近 100 条，请按需导出备份。完成 Giscus 配置后可接通共享留言。";
          setupLocalGuestbook(container);
        } else {
          notice.textContent = "茶会留言板正在准备中，站长接通 GitHub 留言服务后即可使用。";
        }
        return;
      }
      const directLink = container.querySelector("#guestbook-direct-link");
      if (directLink && config.discussionUrl) directLink.href = config.discussionUrl;
      notice.textContent = "登录 GitHub 后就能留言和回复。内容会公开保存在 GitHub Discussions。";
      const script = document.createElement("script");
      script.src = "https://giscus.app/client.js";
      script.async = true;
      script.crossOrigin = "anonymous";
      const attributes = {repo: config.repo, "repo-id": config.repoId, category: config.category,
        "category-id": config.categoryId, mapping: config.discussionNumber ? "number" : "specific",
        term: String(config.discussionNumber || "KING桑の放课后茶会 · 留言板"),
        strict: "1", "reactions-enabled": "1", "emit-metadata": "0", "input-position": "top",
        theme: theme === "night" ? "dark" : "light", lang: "zh-CN", loading: "lazy"};
      for (const [key, value] of Object.entries(attributes)) script.setAttribute(`data-${key}`, value);
      script.addEventListener("error", () => { notice.textContent = "评论框暂时没能加载。可以点上面的链接，在 GitHub 查看和发表公开留言。"; });
      container.querySelector(".giscus").append(script);
    } catch {
      if (container.isConnected) notice.textContent = "留言配置读取失败，请刷新重试。";
    }
  }

  function pageReady() {
    // The player and audio element persist while Material swaps the page content.
    document.querySelector(".md-header__inner")?.append(tools);
    document.body.dataset.mdColorScheme = theme === "night" ? "slate" : "default";
    openPanel(false);
    mountPagePlayer();
    setupCourse();
    scheduleBackToTop();
    void setupGuestbook();
  }
  if (typeof document$ !== "undefined") document$.subscribe(pageReady);
  else pageReady();
})();
