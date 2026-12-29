/* A single listening view for the header, title page, club room and profile. */
(() => {
  "use strict";
  const paths = {
    close: "M5 5l14 14M5 19 19 5",
    search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0ZM16 16l5 5",
    down: "M6 9l6 6 6-6",
    heart: "M12 21 3.8 13C-3 6.1 6.1-.9 12 6 17.9-.9 27 6.1 20.2 13Z",
    play: "M7 4v16l13-8Z", pause: "M6 5h4v14H6zM14 5h4v14h-4z",
    prev: "M5 5v14M19 5 8 12l11 7Z", next: "M19 5v14M5 5l11 7-11 7Z",
    shuffle: "M2 6h2c6 0 9 12 15 12h3m-3-3 3 3-3 3M2 18h2q3 0 5-3m5-6q2-3 5-3h3m-3-3 3 3-3 3",
    list: "M3 12V9a4 4 0 0 1 4-4h13l-3-3m3 3-3 3M21 12v3a4 4 0 0 1-4 4H4l3 3m-3-3 3-3",
    one: "M3 12V9a4 4 0 0 1 4-4h13l-3-3m3 3-3 3M21 12v3a4 4 0 0 1-4 4H4l3 3m-3-3 3-3M10 11l2-2v6",
    volume: "M3 9h4l5-4v14l-5-4H3zM16 9a4.5 4.5 0 0 1 0 6M19 6a8.4 8.4 0 0 1 0 12",
    mute: "M3 9h4l5-4v14l-5-4H3zM16 10l5 5m0-5-5 5",
    plus: "M5 12h14M12 5v14", check: "M4 12l5 5L20 6",
    locate: "M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM12 2v4m0 12v4M2 12h4m12 0h4M12 12h.1",
    music: "M9 17V5l12-2v12M9 17a3.5 3 0 1 1-7 0 3.5 3 0 0 1 7 0Zm12-2a3.5 3 0 1 1-7 0 3.5 3 0 0 1 7 0Z",
  };
  const modes = {shuffle: "随机播放", list: "列表循环", one: "单曲循环"};
  const time = seconds => Number.isFinite(seconds) && seconds >= 0
    ? Math.floor(seconds / 60) + ":" + String(Math.floor(seconds) % 60).padStart(2, "0") : "–:––";
  function icon(name) {
    return '<svg aria-hidden="true" viewBox="0 0 24 24" class="music-icon icon-' + name +
      '"><path d="' + paths[name] + '"/></svg>';
  }
  function label(button, text) {
    button.title = text;
    button.setAttribute("aria-label", text);
  }

  window.TeaMusicPanel = function ({audio, url, make, load, playPause, skip, remember, seekTo}) {
    const panel = make("dialog", "tea-music-panel");
    panel.id = "tea-music-panel";
    panel.hidden = true;
    panel.setAttribute("aria-labelledby", "music-heading");
    // Only static control markup goes here. Song names and metadata use textContent.
    panel.innerHTML = `
      <section class="music-deck">
        <div id="music-heading">放课后点歌台</div>
        <div class="music-record"><div class="music-sleeve">${icon("music")}<img alt="" hidden></div></div>
        <div class="music-info">
          <div aria-live="polite"><strong class="music-now-playing">正在读取曲库…</strong><span class="music-artist"></span></div>
          <button class="music-like" aria-label="喜欢这首歌" disabled>${icon("heart")}</button>
        </div>
        <div class="music-timeline">
          <span>0:00</span><input class="music-seek" type="range" aria-label="播放进度" min="0" max="1000" step="1" value="0" disabled><span>–:––</span>
        </div>
        <div class="music-transport">
          <button class="music-prev" aria-label="上一首" title="上一首" disabled>${icon("prev")}</button>
          <button class="music-play" aria-label="播放" disabled>${icon("play")}${icon("pause")}</button>
          <button class="music-next" aria-label="下一首" title="下一首" disabled>${icon("next")}</button>
        </div>
        <div class="music-options">
          <button class="music-mode" disabled></button>
          <button class="music-mute" aria-label="静音"></button>
          <input class="music-volume" type="range" min="0" max="1" step=".01" aria-label="背景音乐音量">
          <span class="music-percent"></span>
        </div>
        <div class="music-status" role="status"></div>
      </section>
      <section class="music-library" aria-label="歌曲目录">
        <div class="music-tabs" role="group" aria-label="浏览歌曲">
          <button data-view="library" aria-pressed="true">歌单</button>
          <button data-view="liked" aria-pressed="false">我喜欢</button>
          <button data-view="pending" aria-pressed="false">待播<span class="music-pending-count"></span></button>
          <button data-view="lyrics" aria-pressed="false" hidden>歌词</button>
          <button class="music-lyrics-toggle" aria-label="显示中文译文" aria-pressed="true" hidden>译</button>
        </div>
        <p class="music-lyrics-missing" hidden>这首歌还没有歌词，可以试试下面的歌。</p>
        <section class="music-lyrics" aria-label="同步歌词" hidden>
          <div class="music-lyrics-scroll" tabindex="0" aria-label="点击歌词跳转到这一句"></div>
          <button class="music-lyrics-follow" hidden>${icon("locate")}回到当前</button>
        </section>
        <div class="music-filters">
          <label class="music-playlist-picker"><select class="music-playlist-select" aria-label="选择歌单" disabled></select>${icon("down")}</label>
          <label class="music-search">${icon("search")}<input type="search" placeholder="搜索全部歌曲或歌手" aria-label="搜索歌曲或歌手" autocomplete="off"></label>
          <span class="music-pending-info" hidden></span><button class="music-clear" hidden>清空待播</button>
          <button class="music-locate" title="定位当前歌曲" aria-label="定位当前歌曲">${icon("locate")}</button>
        </div>
        <div class="music-track-list" role="list" aria-label="歌曲"></div>
      </section>
      <button class="music-close" aria-label="关闭歌曲目录" title="关闭歌曲目录" autofocus>${icon("close")}</button>`;
    document.body.append(panel);
    const find = selector => panel.querySelector(selector);
    const close = find(".music-close"), list = find(".music-track-list");
    const playlist = find("select"), search = find(".music-search input");
    const cover = find(".music-sleeve img"), title = find(".music-now-playing");
    const favorite = find(".music-info .music-like"), mode = find(".music-mode");
    const seek = find(".music-seek"), volume = find(".music-volume"), mute = find(".music-mute");
    const currentTime = find(".music-timeline span"), total = find(".music-timeline span:last-child");
    const play = find(".music-play"), locate = find(".music-locate");
    const tabs = [...panel.querySelectorAll("[data-view]")];
    const lyrics = window.TeaMusicLyrics({panel, audio, seekTo, make, time});
    let model, view = "library", previousVolume = audio.volume || .4;

    function picture(img, src) {
      if (!src) {
        img.hidden = true;
        img.removeAttribute("src");
      } else if (img.src !== url(src)) {
        img.hidden = false;
        img.onerror = () => { img.hidden = true; };
        img.src = url(src);
      }
    }
    function heart(button, song) {
      const liked = model.liked.includes(song.id);
      button.setAttribute("aria-pressed", String(liked));
      label(button, (liked ? "取消喜欢" : "喜欢") + " · " + song.title);
    }
    function markPending(button, song) {
      const queued = model.pending.includes(song.id);
      button.innerHTML = icon(view === "pending" ? "close" : queued ? "check" : "plus");
      button.setAttribute("aria-pressed", String(queued));
      label(button, (queued ? "移出待播" : "加入待播") + " · " + song.title);
    }
    function updateCount() {
      find(".music-pending-count").textContent = model.pending.length ? " " + model.pending.length : "";
    }
    function toggleLike(song) {
      model.toggleLike(song.id);
      remember();
      sync();
      if (view === "liked") render(true);
      else for (const row of list.children) {
        if (row.dataset.id === song.id) heart(row.querySelector(".music-like"), song);
      }
    }
    function rowFor(song) {
      const row = make("div", "music-row");
      row.setAttribute("role", "listitem");
      row.dataset.id = song.id;
      const button = make("button", "music-track");
      const art = make("span", "music-thumbnail");
      const img = new Image();
      img.alt = "";
      img.loading = "lazy";
      picture(img, song.thumb || song.cover);
      art.innerHTML = icon("music");
      art.append(img);
      const info = make("span", "music-row-info");
      // Keep version names visible even where the main title has to truncate.
      const version = song.title.match(/^(.+?)\s*·\s*([^·]+版)$/);
      const artist = song.artist || song.collection;
      info.append(make("strong", "", version?.[1] || song.title),
        make("small", "", version ? version[2] + " · " + artist : artist));
      if (song.lyrics?.length && view !== "lyrics") {
        const tag = make("span", "music-lyrics-tag", "词");
        tag.title = "有同步歌词";
        info.lastChild.prepend(tag);
      }
      const number = view === "pending" ? model.pending.indexOf(song.id) + 1 : song.number;
      const index = make("span", "music-number", String(number ?? "").padStart(2, "0"));
      button.append(index, art, info, make("span", "music-duration", time(song.duration)));
      button.title = song.title + " · " + (song.artist || song.collection);
      button.addEventListener("click", () => {
        if (song === model.current && view !== "pending" && model.fromLikes === (view === "liked")
            && (model.fromLikes || song.playlist === model.playlist.id)) return playPause();
        model.select(song, view);
        if (view === "library") playlist.value = song.playlist;
        load();
      });
      const like = make("button", "music-like");
      like.innerHTML = icon("heart");
      heart(like, song);
      like.addEventListener("click", () => toggleLike(song));
      const add = make("button", "music-add");
      markPending(add, song);
      add.addEventListener("click", () => {
        model.togglePending(song.id);
        remember();
        updateCount();
        if (view === "pending") render(true);
        else markPending(add, song);
      });
      row.append(button, like, add);
      return row;
    }
    function render(preserve = false) {
      if (!model || !panel.open) return;
      for (const tab of tabs) tab.setAttribute("aria-pressed", String(tab.dataset.view === view));
      updateCount();
      const reading = view === "lyrics";
      const cues = reading && model.current?.lyrics;
      find(".music-filters").hidden = reading;
      find(".music-lyrics-missing").hidden = !reading || Boolean(cues?.length);
      list.hidden = Boolean(cues?.length);
      lyrics.show(cues);
      if (list.hidden) return;
      const top = list.scrollTop;
      const focused = document.activeElement;
      const focusRow = focused.closest(".music-row");
      const rows = reading ? [...model.songs.values()].filter(s => s.lyrics?.length)
        : model.search(view, search.value, playlist.value);
      const queued = view === "pending";
      playlist.parentElement.hidden = view !== "library";
      search.parentElement.hidden = queued;
      search.placeholder = view === "liked" ? "搜喜欢的歌" : "搜歌名或歌手";
      locate.hidden = queued;
      find(".music-pending-info").hidden = !queued;
      find(".music-pending-info").textContent = model.mode === "one" ? "单曲循环中，点下一首继续" : "接下来按顺序播放";
      find(".music-clear").hidden = !queued || !rows.length;
      list.replaceChildren(...rows.map(rowFor));
      if (!rows.length) {
        const empty = make("div", "music-empty");
        empty.textContent = search.value.trim() ? "没找到这首歌，换个关键词试试。" : queued
          ? "点歌曲旁的 ＋，把想听的歌加入待播。" : view === "liked"
          ? "点歌曲旁的爱心，喜欢的歌会留在这里。" : "这份歌单还没有歌曲。";
        list.append(empty);
      }
      list.scrollTop = preserve ? top : 0;
      for (const row of list.children) {
        if (!row.dataset.id) continue;
        if (row.dataset.id === model.current?.id) {
          row.classList.add("is-current");
          row.querySelector(".music-track").setAttribute("aria-current", "true");
        }
        if (focusRow && row.dataset.id === focusRow.dataset.id) {
          row.querySelector("." + focused.className)?.focus({preventScroll: true});
        }
      }
    }
    function browse(next) {
      view = next;
      search.value = "";
      render();
      if (view === "library" || view === "liked") revealSong();
    }
    function revealSong() {
      const row = find(".is-current");
      if (!row) return;
      const offset = row.getBoundingClientRect().top - list.getBoundingClientRect().top;
      const height = row.offsetHeight;
      if (offset < 0 || offset + height > list.clientHeight) {
        const before = Math.max(0, Math.floor(list.clientHeight / height / 2));
        list.scrollTop += offset - before * height;
      }
    }
    function locateCurrent() {
      if (!model?.current) return;
      const song = model.current;
      playlist.value = song.playlist;
      browse(model.fromLikes && model.liked.includes(song.id) ? "liked" : "library");
      if (!find(".is-current")) {
        search.value = song.title;
        render();
      }
      revealSong();
    }
    function sync() {
      const song = model?.current;
      panel.dataset.playing = String(!audio.paused);
      label(play, audio.paused ? "播放" : "暂停");
      for (const button of panel.querySelectorAll(".music-transport button, .music-mode, .music-info .music-like, .music-locate")) {
        button.disabled = !song;
      }
      if (!model) return;
      mode.innerHTML = icon(model.mode) + modes[model.mode];
      label(mode, "切换播放模式，当前为" + modes[model.mode]);
      if (!song) { title.textContent = "还没有歌曲"; return; }
      heart(favorite, song);
      if (title.textContent !== song.title) title.textContent = title.title = song.title;
      const artist = song.artist || song.collection;
      const subtitle = model.fromLikes && model.liked.includes(song.id) ? artist + " · 我喜欢" : artist;
      const credit = find(".music-artist");
      if (credit.textContent !== subtitle) credit.textContent = subtitle;
      if (panel.open) {
        picture(cover, song.cover);
        panel.style.setProperty("--cover", cover.hidden ? "none" : 'url("' + cover.src + '")');
      }
    }
    function progress(seconds, duration) {
      lyrics.update(seconds);
      const ready = Number.isFinite(duration) && duration > 0;
      seek.disabled = !ready;
      const ratio = ready ? Math.min(1, seconds / duration) : 0;
      seek.value = String(Math.round(ratio * 1000));
      seek.style.setProperty("--elapsed", ratio * 100 + "%");
      currentTime.textContent = time(seconds);
      total.textContent = time(ready ? duration : model?.current?.duration);
      seek.setAttribute("aria-valuetext", currentTime.textContent + " / " + total.textContent);
    }
    function syncVolume() {
      const value = audio.muted ? 0 : audio.volume;
      volume.value = String(value);
      const percent = Math.round(value * 100) + "%";
      volume.style.setProperty("--elapsed", percent);
      volume.setAttribute("aria-valuetext", percent);
      find(".music-percent").textContent = percent;
      mute.innerHTML = icon(value ? "volume" : "mute");
      label(mute, value ? "静音" : "取消静音");
      if (value) previousVolume = value;
    }
    for (const tab of tabs) tab.addEventListener("click", () => browse(tab.dataset.view));
    locate.addEventListener("click", locateCurrent);
    search.addEventListener("input", () => render());
    // On phones the keyboard can cover the results without resizing the layout viewport.
    const viewport = window.visualViewport;
    function fitSearch() {
      if (!panel.open) return;
      const keyboard = viewport.scale === 1 && innerHeight - viewport.height > 120 &&
        (document.activeElement === search || panel.hasAttribute("data-keyboard"));
      panel.toggleAttribute("data-keyboard", keyboard);
      if (keyboard) {
        panel.style.setProperty("--visible-height", viewport.height + "px");
        panel.style.setProperty("--visible-top", viewport.offsetTop + "px");
      }
    }
    viewport?.addEventListener("resize", fitSearch);
    viewport?.addEventListener("scroll", fitSearch);
    panel.addEventListener("close", () => panel.removeAttribute("data-keyboard"));
    // The picker only filters the library. Selecting a track changes playback.
    playlist.addEventListener("change", () => browse("library"));
    favorite.addEventListener("click", () => toggleLike(model.current));
    find(".music-clear").addEventListener("click", () => {
      model.pending.length = 0;
      remember();
      render();
    });
    play.addEventListener("click", playPause);
    find(".music-prev").addEventListener("click", () => skip(-1));
    find(".music-next").addEventListener("click", () => skip(1));
    mode.addEventListener("click", () => { model.cycleMode(); sync(); render(true); });
    seek.addEventListener("input", () => seekTo(Number(seek.value) / 1000 * audio.duration));
    volume.addEventListener("input", () => { audio.muted = false; audio.volume = Number(volume.value); });
    mute.addEventListener("click", () => {
      if (!audio.volume) { audio.volume = previousVolume; audio.muted = false; }
      else audio.muted = !audio.muted;
    });
    audio.addEventListener("volumechange", syncVolume);
    syncVolume();
    close.addEventListener("click", () => panel.close());
    panel.addEventListener("click", event => {
      if (event.target !== panel) return;
      const r = panel.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) panel.close();
    });
    return {
      panel, sync, progress, status: find(".music-status"),
      attach(data) {
        model = data;
        find('[data-view="lyrics"]').hidden = ![...model.songs.values()].some(s => s.lyrics?.length);
        for (const p of model.playlists) {
          const option = new Option(p.title + " · " + p.tracks.length, p.id);
          option.disabled = !p.tracks.length;
          playlist.add(option);
        }
        playlist.value = model.playlist.id;
        playlist.disabled = !model.songs.size;
        sync();
        render();
      },
      show(showLyrics) {
        panel.hidden = false;
        panel.showModal();
        close.focus({preventScroll: true});
        sync();
        if (showLyrics) browse("lyrics");
        else if (model?.current && view !== "lyrics") locateCurrent();
        else render();
      },
      changed() {
        render(true);
        if (panel.open && !search.value && view !== "pending" && view !== "lyrics") revealSong();
      },
      unavailable() { title.textContent = "暂时无法读取曲库"; }
    };
  };
})();
