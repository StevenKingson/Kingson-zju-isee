/* The title screen reads only the existing gallery catalogue. Room artwork lives in CSS. */
((global) => {
  "use strict";
  const paths = {
    door: "M3 21h18M5 21V4l10-2v19M15 5h4v16M12 12h-.1",
    back: "M20 12H4m7-7-7 7 7 7", arrow: "M4 12h16m-7-7 7 7-7 7",
    external: "M6 18 18 6M7 6h11v11",
    search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0ZM16 16l5 5",
    moon: "M20.6 14.1A9 9 0 0 1 9.9 3.4 9 9 0 1 0 20.6 14.1Z",
    sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M19 5l-1.5 1.5m-11 11L5 19",
    shuffle: "M2 6h2c6 0 9 12 15 12h3m-3-3 3 3-3 3M2 18h2q3 0 5-3m5-6q2-3 5-3h3m-3-3 3 3-3 3",
    heart: "M12 21 3.8 13C-3 6.1 6.1-.9 12 6 17.9-.9 27 6.1 20.2 13Z",
    expand: "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6",
    options: "M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM18 17a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z",
    play: "M7 4v16l13-8Z", pause: "M8 5v14m8-14v14",
    prev: "M5 5v14M19 5 8 12l11 7Z", next: "M19 5v14M5 5l11 7-11 7Z",
    close: "M5 5l14 14M5 19 19 5"
  };
  function icon(host, name) {
    host.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" viewBox="0 0 24 24"><path d="' + paths[name] + '"/></svg>';
  }
  function catalog(albums) {
    return albums.filter(album => album.background !== false).flatMap(album => album.images.map(picture => ({
      key: album.id + "/" + picture.number,
      id: album.id, number: String(picture.number).padStart(3, "0"), src: picture.src
    })));
  }
  function pool(items, preference) {
    const existing = new Set(items.map(item => item.key));
    const saved = Array.isArray(preference.saved) ? preference.saved.filter(key => existing.has(key)) : [];
    const mode = preference.mode === "fixed" && existing.has(preference.fixed) ? "fixed"
      : preference.mode === "favorites" && saved.length ? "favorites" : "all";
    return {mode, saved, fixed: existing.has(preference.fixed) ? preference.fixed : null};
  }
  function choose(items, preference, last) {
    if (preference.mode === "fixed" && !last) return items.find(item => item.key === preference.fixed);
    const allowed = preference.mode === "favorites" ? items.filter(item => preference.saved.includes(item.key)) : items;
    const candidates = allowed.length > 1 ? allowed.filter(item => item.key !== last) : allowed;
    return candidates[Math.floor(Math.random() * candidates.length)];
  }
  function mount(stage, url, signal) {
    const find = selector => stage.querySelector(selector);
    const listen = (node, event, fn) => node.addEventListener(event, fn, {signal});
    const title = find(".title-screen"), club = find(".club-screen");
    const go = find("[data-enter]"), back = find("[data-leave]");
    const status = find("#background-status"), preferences = find(".art-preferences");
    const viewer = find(".art-viewer"), full = find("[data-full]");
    const settings = find("[data-options]"), heart = find("[data-star]");
    const shuffle = find("#change-background"), source = find("#background-source");
    const storage = "tea-home-art-v1";
    let current, items, preference, active = 0, noticeTimer, request = 0;
    const layers = stage.querySelectorAll(".art-plane");
    stage.querySelectorAll("[data-icon]").forEach(el => icon(el, el.dataset.icon));

    function notify(text) {
      clearTimeout(noticeTimer);
      status.textContent = text;
      noticeTimer = setTimeout(() => { status.textContent = ""; }, 2400);
    }
    // Reduce the full-size scan before the shallow perspective projection.
    // Sampling a 1920px-wide image directly onto a print can alias the faces.
    function loadPhotos() {
      for (const print of club.querySelectorAll("canvas[data-photo]")) {
        const original = new Image();
        original.onload = () => {
          if (signal.aborted) return;
          const context = print.getContext("2d");
          if (!context) return;
          context.imageSmoothingQuality = "high";
          context.drawImage(original, 0, 0, print.width, print.height);
        };
        original.src = url("assets/artbooks/k-on-2009-2012/" + print.dataset.photo + ".jpg");
      }
    }
    function scene(room, focus) {
      title.inert = room;
      club.inert = !room;
      if (room && !club.classList.contains("visited")) {
        club.classList.add("visited");
        loadPhotos();
      }
      stage.dataset.scene = room ? "room" : "title";
      if (focus) {
        const address = new URL(location.href);
        address.hash = room ? "clubroom" : "";
        history.replaceState(history.state, "", address);
        (room ? back : go).focus({preventScroll: true});
      }
    }
    scene(location.hash === "#clubroom", false);
    listen(go, "click", () => scene(true, true));
    listen(back, "click", () => scene(false, true));
    listen(global, "hashchange", () => scene(location.hash === "#clubroom", false));
    const theme = find("[data-scheme]");
    function showTheme() {
      const dark = document.documentElement.dataset.teaTheme === "night";
      icon(theme, dark ? "sun" : "moon");
      theme.title = global.teaThemeClock?.mode !== "system" ? "恢复跟随系统主题"
        : dark ? "切换到白天主题" : "切换到夜晚主题";
      theme.setAttribute("aria-label", theme.title);
    }
    showTheme();
    listen(global, "tea-theme-change", showTheme);
    listen(theme, "click", () => document.querySelector(".tea-theme-button")?.click());
    listen(find("[data-search]"), "click", () => {
      const toggle = document.querySelector("#__search");
      if (toggle && !toggle.checked) toggle.click();
      document.querySelector(".md-search__input")?.focus();
    });
    const weather = find(".home-weather");
    for (let i = 0; i < 13; i++) {
      const petal = document.createElement("i");
      petal.style.left = (Math.random() * 110 - 5) + "%";
      petal.style.animationDelay = -(Math.random() * 16) + "s";
      petal.style.animationDuration = (12 + Math.random() * 12) + "s";
      weather.append(petal);
    }

    function updateStar() {
      const saved = preference.saved.includes(current.key);
      heart.setAttribute("aria-pressed", String(saved));
      heart.title = saved ? "取消收藏当前背景" : "收藏当前背景";
      heart.setAttribute("aria-label", heart.title);
      shuffle.title = preference.mode === "favorites" ? "从收藏中随机换一张" : "随机换一张背景";
    }
    function persist() {
      try { localStorage.setItem(storage, JSON.stringify(preference)); }
      catch { notify("浏览器未允许保存，本次选择仅在本页有效。"); }
    }
    async function show(item) {
      const token = ++request;
      const original = new Image();
      original.alt = "";
      original.src = url(item.src);
      shuffle.disabled = true;
      try {
        await original.decode();
      } catch {
        if (token === request && !signal.aborted) {
          shuffle.disabled = false;
          notify("这张图片未能加载，点随机按钮再试一次。");
        }
        return;
      }
      if (token !== request || signal.aborted) return;
      current = item;
      const next = 1 - active;
      layers[next].replaceChildren(original);
      layers[next].style.setProperty("--print", 'url("' + original.src + '")');
      layers[next].classList.add("is-visible");
      layers[active].classList.remove("is-visible");
      active = next;
      stage.dataset.art = item.number;
      const gallery = new URL(url("acg/gallery/"));
      gallery.searchParams.set("album", item.id);
      gallery.searchParams.set("image", Number(item.number));
      source.href = gallery.href;
      source.textContent = "画集 " + item.number;
      for (const button of [settings, heart, full, shuffle]) button.disabled = false;
      if (preference.mode === "fixed" && preference.fixed !== item.key) {
        preference.fixed = item.key;
        persist();
      }
      updateStar();
    }
    function setAlbums(albums) {
      if (signal.aborted) return;
      items = catalog(albums);
      if (!items.length) return notify("暂无可用的背景插图");
      let stored;
      try { stored = JSON.parse(localStorage.getItem(storage)); } catch {}
      preference = pool(items, stored || {});
      show(choose(items, preference));
    }
    listen(shuffle, "click", () => {
      const item = choose(items, preference, current?.key);
      if (item === current) return notify("仅收藏了一张，可在背景偏好中切换到全部画集。");
      show(item);
    });
    listen(heart, "click", () => {
      const saved = preference.saved;
      if (saved.includes(current.key)) {
        saved.splice(saved.indexOf(current.key), 1);
        if (preference.mode === "favorites" && !saved.length) preference.mode = "all";
        notify("已取消收藏 · " + current.number);
      } else {
        saved.unshift(current.key);
        notify("已收藏 · " + current.number);
      }
      persist();
      updateStar();
    });
    function renderPreferences() {
      preferences.querySelectorAll("input").forEach(el => {
        el.checked = el.value === preference.mode;
        el.disabled = el.value === "favorites" && !preference.saved.length;
      });
      const grid = find(".saved-art");
      grid.replaceChildren();
      if (!preference.saved.length) grid.textContent = "点画面下方的心形按钮，收藏喜欢的插图。";
      for (const key of preference.saved) {
        const item = items.find(entry => entry.key === key);
        const button = document.createElement("button");
        button.type = "button";
        const thumb = new Image();
        thumb.src = url(item.src);
        thumb.loading = "lazy";
        thumb.alt = "";
        button.dataset.key = key;
        button.append(thumb, "画集 " + item.number);
        grid.append(button);
      }
    }
    listen(settings, "click", () => { renderPreferences(); preferences.showModal(); });
    listen(find("[data-dismiss]"), "click", () => preferences.close());
    if (!("closedBy" in preferences)) {
      // Older browsers target both the backdrop and empty padding at the dialog.
      const onBackdrop = event => {
        if (event.target !== preferences) return false;
        const {left, right, top, bottom} = preferences.getBoundingClientRect();
        return event.clientX < left || event.clientX >= right || event.clientY < top || event.clientY >= bottom;
      };
      let startedOutside = false;
      listen(preferences, "pointerdown", event => { startedOutside = onBackdrop(event); });
      listen(preferences, "click", event => {
        if (startedOutside && onBackdrop(event)) preferences.close();
        startedOutside = false;
      });
    }
    listen(preferences, "change", e => {
      preference.mode = e.target.value;
      if (preference.mode === "fixed") preference.fixed = current.key;
      persist();
      updateStar();
    });
    listen(find(".saved-art"), "click", event => {
      const button = event.target.closest("button");
      if (!button) return;
      show(items.find(entry => entry.key === button.dataset.key));
      preferences.close();
    });
    function closeViewer() {
      if (viewer.hidden) return;
      if (document.fullscreenElement === viewer) document.exitFullscreen().catch(() => {});
      viewer.hidden = true;
      for (const el of stage.children) if (el !== viewer) el.inert = el === club;
      full.focus({preventScroll: true});
    }
    listen(full, "click", () => {
      viewer.querySelector("img").src = url(current.src);
      viewer.hidden = false;
      for (const el of stage.children) if (el !== viewer) el.inert = true;
      find("[data-close-full]").focus({preventScroll: true});
      // The fixed overlay is also usable on devices without the Fullscreen API.
      viewer.requestFullscreen?.().catch(() => {});
    });
    listen(viewer, "click", closeViewer);
    listen(document, "fullscreenchange", () => {
      if (!document.fullscreenElement) closeViewer();
    });
    // Check overlays before their own Escape handlers can close them.
    global.addEventListener("keydown", event => {
      if (event.key !== "Escape" || preferences.open || document.querySelector("#__search:checked")
          || document.querySelector(".tea-music-panel:not([hidden])")) return;
      if (!viewer.hidden) closeViewer();
      else if (stage.dataset.scene === "room") scene(false, true);
    }, {capture: true, signal});
    signal.addEventListener("abort", () => { clearTimeout(noticeTimer); preferences.close(); });
    return {setAlbums};
  }
  const api = {mount, catalog, pool, choose};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else global.TeaHome = api;
})(globalThis);
