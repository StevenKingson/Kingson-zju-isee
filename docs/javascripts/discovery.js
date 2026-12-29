((global) => {
  "use strict";
  function safePath(value, root) {
    if (typeof value !== "string" || value.length > 600) return null;
    try {
      const target = new URL(value, root);
      if (target.origin !== root.origin || !target.pathname.startsWith(root.pathname)
        || target.username || target.password || !target.pathname.endsWith("/")) return null;
      return target.pathname.slice(root.pathname.length);
    } catch { return null; }
  }
  function cleanEntries(value, root, limit = 200) {
    if (!Array.isArray(value)) return [];
    const seen = new Set();
    return value.filter((item) => item && typeof item.title === "string")
      .map((item) => ({ url: safePath(item.url, root), title: item.title.trim().slice(0, 160),
        time: Number.isFinite(item.time) ? item.time : 0 }))
      .filter((item) => item.url !== null && item.title && !seen.has(item.url) && seen.add(item.url))
      .slice(0, limit);
  }
  const normalize = value => value.normalize("NFKC").toLocaleLowerCase();
  function termsMatch(text, query) {
    const normalized = normalize(text);
    return normalize(query).trim().split(/\s+/).every(term => normalized.includes(term));
  }
  function filterCourses(courses, filters, saved = new Set()) {
    // "电设 2" means the second course, even if the first has an 实验 2.
    const compact = normalize(filters.q).replace(/\s+/g, "");
    const isAlias = course => normalize(course.aliases || "").split(/\s+/).includes(compact);
    const exact = compact && courses.some(isAlias);
    return courses.filter(course => {
      const files = course.materials || [];
      const text = [course.title, course.aliases, course.category, course.group, course.year,
        ...files.map(file => file.title)].join(" ");
      return (!filters.year || course.year === filters.year)
        && (!filters.category || course.category === filters.category)
        && (filters.type !== "reports" || course.reports)
        && (filters.type !== "materials" || files.length || course.downloads > 0 || course.inline)
        && (filters.type !== "downloads" || course.downloads > 0)
        && (!filters.downloads || course.downloads > 0)
        && (filters.type !== "saved" || saved.has(course.url))
        && (exact ? isAlias(course) : termsMatch(text, filters.q));
    });
  }
  if (typeof module !== "undefined" && module.exports) module.exports = { safePath, cleanEntries, filterCourses };
  if (typeof document === "undefined") return;

  const root = new URL("../", document.currentScript.src);
  const BOOKMARKS = "tea-reading-bookmarks-v1", HISTORY = "tea-reading-history-v1";
  const memory = new Map();
  const temporaryKeys = new Set();
  let pageEvents, catalogue;
  const make = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const link = (title, path, cls = "") => {
    const anchor = make("a", cls, title);
    anchor.href = new URL(path, root).href;
    return anchor;
  };
  function read(key, limit) {
    try {
      if (!temporaryKeys.has(key)) memory.set(key, JSON.parse(localStorage.getItem(key)) || []);
    } catch { /* Keep the in-page fallback. */ }
    return cleanEntries(memory.get(key), root, limit);
  }
  function save(key, entries) {
    memory.set(key, entries);
    try {
      localStorage.setItem(key, JSON.stringify(entries)); temporaryKeys.delete(key); return true;
    } catch { temporaryKeys.add(key); return false; }
  }
  function loadCatalogue() {
    if (!catalogue) catalogue = fetch(new URL("assets/discovery.json", root)).then((response) => {
      if (!response.ok) throw Error("无法读取目录");
      return response.json();
    }).catch((error) => { catalogue = null; throw error; });
    return catalogue;
  }
  const savedPaths = () => new Set(read(BOOKMARKS).map((item) => item.url));
  function changeBookmark(title, url) {
    const entries = read(BOOKMARKS);
    const exists = entries.some((item) => item.url === url);
    const next = exists ? entries.filter((item) => item.url !== url)
      : [{title, url, time: Date.now()}, ...entries].slice(0, 200);
    const persisted = save(BOOKMARKS, next);
    refreshBookmarks();
    const status = document.querySelector(".reading-feedback");
    if (status) status.textContent = persisted ? (exists ? "已移除书签" : "已收藏，可在「阅读书签」找回")
      : "浏览器未允许保存，书签暂存到本次页面关闭前。";
  }
  function bookmarkButton(title, url, compact = false) {
    const button = make("button", `reading-bookmark${compact ? " is-compact" : ""}`);
    button.type = "button";
    button.dataset.bookmarkUrl = url;
    button.dataset.bookmarkTitle = title;
    button.dataset.compact = String(compact);
    button.addEventListener("click", () => changeBookmark(title, url));
    return button;
  }
  function updateStar(button, saved) {
    const selected = saved.has(button.dataset.bookmarkUrl);
    button.textContent = button.dataset.compact === "true" ? (selected ? "★" : "☆")
      : (selected ? "★ 已收藏" : "☆ 收藏本页");
    button.setAttribute("aria-pressed", String(selected));
    button.setAttribute("aria-label", (selected ? "取消收藏：" : "收藏：") + button.dataset.bookmarkTitle);
    button.title = selected ? "点击取消收藏" : "保存在当前浏览器";
  }
  function refreshBookmarks() {
    const saved = savedPaths();
    for (const button of document.querySelectorAll("[data-bookmark-url]")) updateStar(button, saved);
    document.querySelector("[data-course-explorer]")?.dispatchEvent(new Event("bookmarkschange"));
  }

  function setupPageActions() {
    const heading = document.querySelector(".md-content__inner h1");
    const path = safePath(location.href, root);
    if (!heading || !path || path === "desk/" || document.querySelector(".reading-page-actions")) return;
    const history = read(HISTORY, 8).filter((item) => item.url !== path);
    save(HISTORY, [{title: heading.textContent.trim(), url: path, time: Date.now()}, ...history].slice(0, 8));
    // Search results have their own bookmark controls.
    if (path === "course/") return;
    const bar = make("div", "reading-page-actions");
    const status = make("span", "reading-feedback");
    status.setAttribute("role", "status");
    const course = document.querySelector(".course-heading");
    if (course) {
      bar.append(bookmarkButton(heading.textContent.trim(), path, true));
      course.querySelector(".course-trail").after(bar);
      course.after(status);
      refreshBookmarks();
      return;
    }
    const headingRow = heading.closest(".reading-heading");
    if (headingRow) {
      bar.append(bookmarkButton(heading.textContent.trim(), path, true));
      headingRow.append(bar);
      headingRow.after(status);
      refreshBookmarks();
      return;
    }
    bar.append(bookmarkButton(heading.textContent.trim(), path), link("我的书签", "desk/"), status);
    // Keep the record cover clear and put its reading tools beside the biography.
    (document.querySelector(".about-story h2") || heading).after(bar);
    refreshBookmarks();
  }

  function setupCourseIndex(index, signal) {
    if (!index) return;
    // Only pre-open the year level on the overview. On narrow screens Material
    // uses these same checkboxes to show one drawer panel at a time.
    const wide = matchMedia("(min-width: 76.25em)");
    const list = document.querySelector(".md-nav--primary a.md-nav__link--active")?.closest("ul");
    function setYears() {
      if (!list) return;
      const toggles = wide.matches ? ":scope > .md-nav__item--nested > .md-nav__toggle"
        : ".md-nav__item--nested > .md-nav__toggle:checked";
      for (const toggle of list.querySelectorAll(toggles)) {
        toggle.checked = wide.matches;
        toggle.parentElement.querySelector(":scope > nav")?.setAttribute("aria-expanded", String(toggle.checked));
      }
    }
    if (wide.matches) setYears();
    wide.addEventListener("change", setYears, {signal});

    // Material already handles Enter for labels bound to its drawer.
    const menu = index.querySelector('label[for="__drawer"]');
    menu.addEventListener("keydown", event => {
      if (event.key !== " ") return;
      event.preventDefault();
      menu.click();
    });

    const directory = document.querySelector("[data-course-directory]");
    const links = [...index.querySelectorAll(".index-year")];
    const sections = links.map(link => document.getElementById(link.hash.slice(1)));
    if (!sections.length) return;
    let current;
    function highlightYear() {
      // Use the same landing position as the year anchors, allowing for pixel rounding.
      const top = parseFloat(getComputedStyle(sections[0]).scrollMarginTop) + 1;
      const active = sections.findLastIndex(section => section.getBoundingClientRect().top <= top);
      const next = directory.hidden ? null : links[Math.max(0, active)];
      if (next === current) return;
      current?.removeAttribute("aria-current");
      current = next;
      current?.setAttribute("aria-current", "location");
    }
    for (const event of ["resize", "scroll"]) {
      global.addEventListener(event, highlightYear, {signal, passive: true});
    }
    directory.addEventListener("coursefilter", highlightYear, {signal});
    highlightYear();
  }

  function setupExplorer(host, data) {
    const {signal} = pageEvents;
    const directory = document.querySelector("[data-course-directory]");
    const controls = make("div", "finder-controls");
    const field = make("label", "finder-query");
    const input = make("input");
    input.type = "search";
    input.placeholder = "搜课程或资料";
    input.setAttribute("aria-label", "搜课名、简称或资料");
    input.autocomplete = "off";
    field.append(input);
    const types = make("div", "finder-types");
    types.setAttribute("role", "group");
    types.setAttribute("aria-label", "按内容筛选");
    const filters = {q:"", year:"", category:"", type:"", downloads:false};
    const more = make("button", "finder-more", "筛选");
    more.type = "button";
    more.setAttribute("aria-controls", "course-options");
    more.setAttribute("aria-expanded", "false");
    const optionsRow = make("div", "finder-options");
    optionsRow.id = "course-options";
    optionsRow.hidden = true;
    const downloads = make("input");
    downloads.type = "checkbox";
    const downloadLabel = make("label");
    downloadLabel.append(downloads, "有文件下载");
    downloads.addEventListener("change", () => { filters.downloads = downloads.checked; render(); });
    more.addEventListener("click", () => {
      optionsRow.hidden = !optionsRow.hidden;
      more.setAttribute("aria-expanded", String(!optionsRow.hidden));
    });
    const year = make("select"), category = make("select");
    year.setAttribute("aria-label", "学年");
    category.setAttribute("aria-label", "课程类别");
    function options(select, label, values) {
      select.replaceChildren(new Option(label, ""));
      for (const value of new Set(values)) select.add(new Option(value, value));
    }
    options(year, "全部学年", data.courses.map(c => c.year));
    function categories() {
      const courses = data.courses.filter(c => !filters.year || c.year === filters.year);
      const names = courses.map(c => c.category);
      options(category, "全部类别", names);
      category.value = filters.category = names.includes(filters.category) ? filters.category : "";
    }
    const status = make("span", "finder-count");
    status.setAttribute("role", "status");
    const reset = make("button", "finder-reset", "清除筛选");
    reset.type = "button";
    const results = make("div", "finder-results");
    const list = make("ul", "finder-list");
    const feedback = make("p", "reading-feedback");
    feedback.setAttribute("role", "status");
    const info = make("div", "finder-info");
    info.append(status, reset);
    results.append(info, list);
    directory.before(results);

    function render() {
      feedback.textContent = "";
      for (const button of types.children) {
        button.setAttribute("aria-pressed", String(filters.type === button.dataset.filter));
      }
      const selected = [filters.year, filters.category, filters.downloads].filter(Boolean).length;
      more.textContent = selected ? "筛选 · " + selected : "筛选";
      const searching = !!(filters.q.trim() || filters.type || selected);
      if (directory.hidden !== searching) {
        directory.hidden = searching;
        directory.dispatchEvent(new Event("coursefilter"));
      }
      results.hidden = !searching;
      list.replaceChildren();
      if (!searching) return;
      const saved = savedPaths();
      const matches = filterCourses(data.courses, filters, saved);
      status.textContent = matches.length ? matches.length + " 篇笔记" :
        (filters.type === "saved" && !saved.size ? "还没收藏课程。点课名旁的星号就能收藏。" : "没找到，试试简称或少选一项。");
      for (const course of matches) {
        const row = make("li");
        const note = make("div");
        note.append(link(course.title, course.url, "finder-name"),
          make("small", "", [course.year, course.group, course.term, course.summary].filter(Boolean).join(" · ")));
        const files = course.materials || [];
        const star = bookmarkButton(course.title, course.url, true);
        updateStar(star, saved);
        row.append(note);
        if (files.length || course.inline) {
          const label = course.reports ? "实验报告" : "资料";
          row.append(link(label + " →", course.url + "#materials", "finder-materials"));
        }
        row.append(star);
        // A query for a particular assignment can go directly to that page.
        if (filters.q.trim()) {
          const matching = files.filter(file => termsMatch(file.title, filters.q));
          for (const item of matching) row.append(link(item.title, item.url, "finder-child"));
        }
        list.append(row);
      }
    }
    for (const [value, text] of [["reports", "实验报告"], ["materials", "有资料"], ["saved", "已收藏"]]) {
      const button = make("button", "", text);
      button.type = "button";
      button.dataset.filter = value;
      button.addEventListener("click", () => {
        filters.type = filters.type === value ? "" : value;
        render();
      });
      types.append(button);
    }
    function clear() {
      input.value = year.value = filters.q = filters.year = filters.category = filters.type = "";
      downloads.checked = filters.downloads = false;
      categories(); render();
    }
    reset.addEventListener("click", () => { clear(); input.focus(); });
    document.querySelector(".course-index").addEventListener("click", event => {
      if (directory.hidden && event.target.closest("a") && !event.ctrlKey && !event.metaKey) clear();
    });
    input.addEventListener("input", () => { filters.q = input.value; render(); });
    category.addEventListener("change", () => { filters.category = category.value; render(); });
    year.addEventListener("change", () => { filters.year = year.value; categories(); render(); });
    host.addEventListener("bookmarkschange", () => {
      if (filters.type === "saved") render();
    }, {signal});
    function fromOldIndex() {
      if (location.hash === "#_2" || location.hash === "#_3") {
        filters.type = location.hash === "#_2" ? "reports" : "materials";
        render();
      } else if (directory.hidden && directory.contains(document.getElementById(location.hash.slice(1)))) clear();
    }
    controls.append(field, more, types);
    optionsRow.append(year, category, downloadLabel);
    host.replaceChildren(controls, optionsRow, feedback);
    host.hidden = false;
    categories(); render(); fromOldIndex();
    global.addEventListener("hashchange", fromOldIndex, {signal});
  }

  function setupCourseReading(signal) {
    const notes = [...document.querySelectorAll(".year-note")];
    if (notes.length) {
      const toggle = make("button", "year-toggle");
      toggle.type = "button";
      const update = () => {
        toggle.textContent = notes.every(note => note.open) ? "收起全部心得" : "展开全部心得";
      };
      toggle.addEventListener("click", () => {
        const open = !notes.every(note => note.open);
        for (const note of notes) note.open = open;
      });
      for (const note of notes) note.addEventListener("toggle", update);
      update();
      const download = document.querySelector('.course-heading ~ p > a[href$="original-source.zip"]');
      if (download) {
        download.parentElement.classList.add("year-tools");
        download.parentElement.prepend(toggle);
      } else document.querySelector(".course-heading ~ h2")?.before(toggle);
    }
    const files = document.querySelector(".course-files");
    if (!files) return;
    const openFromLink = () => {
      const target = document.getElementById(location.hash.slice(1));
      if (target && (files.contains(target) || target.hasAttribute("data-material-anchor"))) files.open = true;
    };
    openFromLink();
    global.addEventListener("hashchange", openFromLink, {signal});
  }

  function renderDesk(host) {
    host.replaceChildren();
    function section(title, entries, kind) {
      const area = make("section", "desk-section");
      const header = make("div", "discovery-heading");
      header.append(make("h2", "", title), make("span", "discovery-count", `${entries.length} 页`));
      area.append(header);
      if (!entries.length) {
        const empty = make("div", "discovery-empty");
        const message = kind === "saved" ? "点页面上的 ☆，就能把想再读的那一页收在这里。"
          : "刚打开过的页面会出现在这里。";
        empty.append(make("p", "", message));
        if (kind === "saved") empty.append(link("去看课程笔记 →", "course/"));
        area.append(empty);
      } else {
        const list = make("ul", "desk-list");
        for (const entry of entries) {
          const item = make("li");
          const copy = make("div"); copy.append(link(entry.title, entry.url));
          if (entry.time) copy.append(make("span", "desk-row-meta", new Date(entry.time).toLocaleDateString("zh-CN")));
          item.append(copy);
          if (kind === "saved") {
            const remove = make("button", "desk-remove", "移除"); remove.type = "button";
            remove.setAttribute("aria-label", `移除书签：${entry.title}`);
            remove.addEventListener("click", () => {
              save(BOOKMARKS, read(BOOKMARKS).filter((p) => p.url !== entry.url));
              renderDesk(host);
              host.querySelector(".desk-section h2")?.focus();
            }, {signal: pageEvents.signal});
            item.append(remove);
          }
          list.append(item);
        }
        area.append(list);
      }
      area.querySelector("h2").tabIndex = -1;
      host.append(area);
    }
    section("我的收藏", read(BOOKMARKS), "saved");
    section("最近浏览", read(HISTORY, 8), "history");
  }

  function setupFriendInfo(info) {
    if (!info || !navigator.clipboard?.writeText || info.querySelector("button")) return;
    const status = make("span", "reading-feedback");
    status.setAttribute("role", "status");
    const action = make("button", "friend-copy", "复制本站信息");
    action.type = "button";
    action.addEventListener("click", async () => {
      const text = [...info.querySelectorAll("dt")].map(label => {
        const value = label.nextElementSibling;
        return label.textContent + "　" + (value.querySelector("a")?.href || value.textContent.trim());
      }).join("\n");
      try {
        await navigator.clipboard.writeText(text);
        status.textContent = "已复制";
      } catch {
        status.textContent = "浏览器未允许复制，请手动选取文字";
      }
    });
    info.after(action, status);
  }

  async function initialize() {
    pageEvents?.abort();
    pageEvents = new AbortController();
    const signal = pageEvents.signal;
    setupPageActions();
    setupCourseReading(signal);
    setupFriendInfo(document.querySelector(".friend-info"));
    const explorer = document.querySelector("[data-course-explorer]");
    const desk = document.querySelector("[data-reading-desk]");
    global.addEventListener("storage", (event) => {
      if ([BOOKMARKS, HISTORY].includes(event.key)) refreshBookmarks();
    }, {signal});
    if (desk) {
      renderDesk(desk);
      global.addEventListener("storage", (event) => {
        if ([BOOKMARKS, HISTORY].includes(event.key)) renderDesk(desk);
      }, {signal});
    }
    // Bookmarks work offline and do not depend on the course catalogue request.
    if (!explorer) return;
    setupCourseIndex(document.querySelector(".course-index"), signal);
    try {
      const data = await loadCatalogue();
      if (signal.aborted) return;
      if (explorer) setupExplorer(explorer, data);
    } catch {
      if (signal.aborted) return;
      // The generated, linked directory is usable without the finder.
      explorer.hidden = true;
    }
  }
  if (global.document$?.subscribe) global.document$.subscribe(initialize);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize);
  else initialize();
})(globalThis);
