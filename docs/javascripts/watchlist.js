(() => {
  "use strict";

  function entries(data) {
    const tag = (items, shelf, season = "") => items.map(item => ({
      ...item, shelf, season, state: item.completed ? "已看完" : item.status
    }));
    return [...data.watching.flatMap(group => tag(group.anime, "watching", group.season)),
      ...tag(data.planned, "planned"), ...tag(data.recommended, "recommended")];
  }

  const normalize = value => value.normalize("NFKC").toLowerCase().replace(/\s+/g, "");
  function results(items, filter, favorites) {
    const query = normalize(filter.query);
    const found = items.filter(item =>
      (query ? normalize(item.title + " " + item.review).includes(query) :
        filter.shelf === "saved" ? favorites.has(item.id) : item.shelf === filter.shelf)
      && (query || filter.shelf !== "watching" || !filter.season || filter.season === item.season)
      && (!filter.status || filter.status === item.state));
    if (filter.order === "score") found.sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
    return found;
  }

  function stats(rows) {
    const scores = rows.map(row => row.score).filter(Number.isFinite);
    return {count: scores.length, comments: rows.filter(row => row.text).length,
      mean: scores.length ? (scores.reduce((total, n) => total + n, 0) / scores.length).toFixed(1) : "—"};
  }
  if (typeof module !== "undefined" && module.exports) module.exports = {entries, results, stats};
  if (typeof document === "undefined" || window.teaWatchlist) return;
  window.teaWatchlist = true;
  const base = new URL("../", document.currentScript.src);
  const local = ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname);
  const savedKey = "tea-diary-saved-v1";
  const recommend = "https://github.com/StevenKingson/Kingson-zju-isee/issues/new?template=anime-recommendation.yml";
  const labels = {watching: "正在追", planned: "打算补", recommended: "疯狂推", saved: "我的收藏"};
  const icons = {
    search: "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0ZM15 15l6 6",
    heart: "M12 21 3.4 12.4C-2.4 6.2 6.2-1.7 12 5.4 17.8-1.7 26.4 6.2 20.6 12.4Z",
    chat: "M21 11.5a9 8 0 0 1-9 8 10 10 0 0 1-4.7-1.2L3 20l1.2-4.7A8 8 0 0 1 3 11.5a9 8 0 1 1 18 0ZM8 10h8M8 13.5h5",
    dice: "M9 2 3 5q-2 1-1 3l5 12q1 2 3 1l11-5q2-1 1-3L17 2q-1-2-3-1ZM7 8h.1M12 11h.1M17 14h.1M14 5h.1M10 17h.1",
    close: "M5 5l14 14M19 5 5 19",
    star: "M12 2l3 6.5 7 .9-5.2 5 1.4 7L12 18l-6.2 3.4 1.4-7L2 9.4l7-.9Z",
    link: "M9 15l6-6M14 5l2-2a4 4 0 1 1 5 6l-4 4a4 4 0 0 1-5 0M10 19l-2 2a4 4 0 1 1-5-6l4-4a4 4 0 0 1 5 0",
    prev: "M15 5l-7 7 7 7", next: "M9 5l7 7-7 7"
  };
  const make = (tag, cls = "", text) => {
    const node = document.createElement(tag);
    node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  function icon(name) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("class", "di-icon di-" + name);
    path.setAttribute("d", icons[name]);
    svg.append(path);
    return svg;
  }
  function button(cls, label, handler, symbol, hiddenText = false) {
    const node = make("button", cls);
    node.type = "button";
    if (symbol) node.append(icon(symbol));
    if (hiddenText) {
      node.setAttribute("aria-label", label);
      node.title = label;
    } else node.append(label);
    if (handler) node.addEventListener("click", handler);
    return node;
  }
  function link(title, url, cls = "") {
    const node = make("a", cls, title);
    node.href = url;
    node.target = "_blank";
    node.rel = "noopener noreferrer";
    return node;
  }
  function select(label, values, change) {
    const node = make("select", "di-select");
    node.setAttribute("aria-label", label);
    for (const [key, title] of values) node.add(new Option(title, key));
    node.addEventListener("change", () => change(node.value));
    return node;
  }
  function poster(item, large = false) {
    const frame = make("span", "di-poster");
    const image = make("img", "di-image");
    image.src = new URL(item.cover, base).href;
    image.alt = large ? item.title + " 视觉图" : "";
    if (!large) image.loading = "lazy";
    image.addEventListener("load", () => {
      if (image.naturalWidth >= image.naturalHeight * .9 && (!item.coverFit || large)) {
        frame.classList.add("di-wide");
        frame.style.setProperty("--di-back", "url(" + JSON.stringify(image.src) + ")");
      }
    });
    frame.append(image);
    if (item.coverOverlay) {
      const overlay = make("img", "di-art-title");
      overlay.src = new URL(item.coverOverlay, base).href;
      overlay.alt = "";
      frame.append(overlay);
    }
    return frame;
  }
  function score(item) {
    const node = make("span", "di-points");
    if (Number.isFinite(item.score)) node.append(icon("star"), String(item.score), make("small", "", " / 10"));
    else node.append(make("small", "", "未评分"));
    return node;
  }
  const drafts = new Map();
  function visitorBox(item, panel, signal) {
    const heading = make("div", "di-talk-title");
    const total = make("span", "di-total", "正在读取…");
    const list = make("div", "di-posts");
    const notice = make("div", "di-note");
    notice.setAttribute("role", "status");
    heading.append(make("h3", "", "大家的短评"), total);
    panel.append(heading);
    if (!local) {
      // Static Pages cannot run SQLite. Keep public feedback in the site's existing
      // GitHub Discussions category, using one stable thread per ID, never local drafts.
      total.textContent = "";
      notice.textContent = "登录 GitHub 后，可在评论里写上你的评分（如 8/10）和短评。";
      const mount = make("div", "giscus");
      panel.append(notice, mount);
      loadDiscussion(mount, item, signal, notice);
      return;
    }
    const form = make("form", "di-form");
    const marks = make("div", "di-marks");
    marks.setAttribute("role", "group");
    marks.setAttribute("aria-label", "我的评分，1 至 10 分，再点一次取消");
    const rating = make("div", "di-rating");
    const value = make("span");
    rating.append(make("span", "", "我的评分"), value);
    let selected = null, mine = null;
    const buttons = Array.from({length: 10}, (_, i) => {
      const btn = button("", String(i + 1), () => {
        choose(selected === i + 1 ? null : i + 1);
        remember();
      });
      btn.setAttribute("aria-label", (i + 1) + " 分");
      return btn;
    });
    marks.append(...buttons);
    function choose(n) {
      selected = n;
      value.textContent = n ? n + " / 10 · 再点取消" : "可单独评分或写短评";
      buttons.forEach((btn, i) => {
        btn.classList.toggle("lit", i < n);
        btn.setAttribute("aria-pressed", String(i + 1 === n));
      });
    }
    const text = make("textarea", "di-input");
    text.rows = 2;
    text.maxLength = 500;
    text.placeholder = "你最想和大家聊聊哪一幕？";
    text.setAttribute("aria-label", "我的短评，最多 500 字");
    const nickname = make("input", "di-input");
    nickname.maxLength = 24;
    nickname.placeholder = "昵称（选填）";
    nickname.setAttribute("aria-label", "昵称");
    nickname.autocomplete = "nickname";
    const spoiler = make("input");
    spoiler.type = "checkbox";
    const spoilerLabel = make("label");
    spoilerLabel.append(spoiler, "含剧透");
    const send = button("di-solid", "发表");
    send.type = "submit";
    const remove = button("di-remove", "撤回", () => {
      if (confirm("撤回你对《" + item.title + "》的评分和短评？")) request({action: "remove"});
    });
    const footer = make("div", "di-form-tools");
    footer.append(nickname, spoilerLabel, remove, send);
    form.append(rating, marks, text, footer);
    form.hidden = true;
    panel.append(form, notice, list);
    const snapshot = () => ({name: nickname.value.trim(), text: text.value.trim(), score: selected, spoiler: spoiler.checked});
    const remember = () => drafts.set(item.id, {...snapshot(), text: text.value, name: nickname.value});
    form.addEventListener("input", remember);
    form.addEventListener("submit", e => {
      e.preventDefault();
      const data = snapshot();
      if (!data.score && !data.text) {
        notice.textContent = "请先选择分数或写一条短评。";
        text.focus();
      } else request(data);
    });
    const info = "本机预览 · 同一台电脑的不同浏览器可互看，不会公开。";
    function render(rows, action) {
      const {mean, count, comments} = stats(rows);
      total.textContent = (count ? "均分 " + mean + " / 10 · " + count + " 人评分" : "暂无评分") + " · " + comments + " 条短评";
      mine = rows.find(row => row.mine);
      const current = drafts.get(item.id) || mine;
      choose(current?.score ?? null);
      text.value = current?.text || "";
      nickname.value = current?.name || "";
      spoiler.checked = !!current?.spoiler;
      remove.hidden = !mine;
      send.textContent = mine ? "更新" : "发表";
      form.hidden = false;
      notice.textContent = (action ? (action === "remove" ? "已撤回。 " : "已保存。 ") : "") + info;
      list.replaceChildren();
      for (const row of rows) {
        if (!row.text) continue;
        const post = make("article", "di-post");
        const meta = make("div");
        meta.append(make("strong", "", row.name + (row.mine ? "（我）" : "")));
        if (row.score) meta.append(make("span", "di-post-score", row.score + " 分"));
        meta.append(make("time", "", new Date(row.updated).toLocaleDateString("zh-CN")));
        const body = make("p", "", row.text);
        post.append(meta);
        if (row.spoiler) {
          body.hidden = true;
          const reveal = button("di-reveal", "含剧透 · 点击展开", () => {
            body.hidden = !body.hidden;
            reveal.textContent = body.hidden ? "含剧透 · 点击展开" : "收起剧透";
            reveal.setAttribute("aria-expanded", String(!body.hidden));
          });
          reveal.setAttribute("aria-expanded", "false");
          post.append(reveal);
        }
        post.append(body);
        list.append(post);
      }
    }
    const refresh = button("di-reload", "刷新", () => request());
    heading.append(refresh);
    let busy = false;
    async function request(data) {
      if (busy || signal.aborted) return;
      busy = true;
      for (const el of [...form.elements, refresh]) el.disabled = true;
      try {
        const endpoint = new URL("_tea/reviews", base);
        endpoint.searchParams.set("id", item.id);
        const res = await fetch(endpoint, {signal, cache: "no-store", ...(data && {
          method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)})});
        if (!res.ok) throw Error();
        const result = await res.json();
        if (data) drafts.delete(item.id);
        if (!signal.aborted) render(result.reviews, data && (data.action || "save"));
      } catch (error) {
        if (signal.aborted) return;
        if (form.hidden) total.textContent = "";
        notice.textContent = data ? "保存失败，已保留输入，请重试。" :
          "本机短评服务未连接。请用网站管理器或 start-preview.bat 打开预览，再点刷新。";
      } finally {
        for (const el of [...form.elements, refresh]) el.disabled = false;
        busy = false;
      }
    }
    request();
  }

  async function loadDiscussion(mount, item, signal, notice) {
    const failed = () => {
      notice.textContent = "评论暂时无法连接，请稍后再试。";
    };
    try {
      const response = await fetch(new URL("assets/giscus.json", base), {signal});
      if (!response.ok) throw Error();
      const config = await response.json();
      if (!mount.isConnected || signal.aborted) return;
      const script = document.createElement("script");
      script.src = "https://giscus.app/client.js";
      script.async = true;
      script.crossOrigin = "anonymous";
      const attrs = {repo: config.repo, "repo-id": config.repoId, category: config.category,
        "category-id": config.categoryId, mapping: "specific", term: "tea-anime-" + item.id,
        strict: "1", "reactions-enabled": "1", "input-position": "top", lang: "zh-CN",
        theme: document.documentElement.dataset.teaTheme === "night" ? "dark" : "light"};
      for (const [key, val] of Object.entries(attrs)) script.setAttribute("data-" + key, val);
      script.addEventListener("error", failed, {signal});
      mount.append(script);
    } catch {
      if (!signal.aborted) failed();
    }
  }

  let lifecycle;
  function diary(target, data, signal) {
    const items = entries(data);
    const seasons = data.watching.map(g => g.season);
    const keyFor = (name, i) => name.match(/\d+/g)?.join("-") || String(i + 1);
    const favorites = new Set();
    try {
      const saved = JSON.parse(localStorage.getItem(savedKey) || "[]");
      if (Array.isArray(saved)) items.forEach(item => { if (saved.includes(item.id)) favorites.add(item.id); });
    } catch { /* private window */ }
    const state = {query: "", order: "", status: "", shelf: "watching", season: ""};
    const anchor = location.hash.slice(1);
    const initial = items.find(item => anchor === "anime-work-" + item.id);
    const oldShelf = Object.keys(labels).find(key => anchor === "anime-" + key);
    if (oldShelf) state.shelf = oldShelf;
    state.season = seasons.find((name, i) => anchor === "anime-watching-season-" + keyFor(name, i)) || "";
    if (initial) {
      state.shelf = initial.shelf;
      state.season = initial.season;
    }
    const counts = document.getElementById("anime-stats");
    const countsData = [[items.length, "部作品"], [items.filter(i => i.completed).length, "部已看完"],
      [items.filter(i => i.review).length, "篇短评"]];
    counts.replaceChildren(...countsData.map(([n, label]) => {
      const part = make("span");
      part.append(make("b", "", String(n)), label);
      return part;
    }));
    const toolbar = make("div", "di-toolbar");
    const tabs = make("div", "di-tabs");
    tabs.setAttribute("role", "group");
    tabs.setAttribute("aria-label", "日记栏目");
    const tabMap = {};
    const filterBar = make("div", "di-filterbar");
    const seasonsBar = make("div", "di-seasons");
    const actions = make("div", "di-actions");
    const searchBox = make("label", "di-searchbox");
    const search = make("input");
    search.type = "search";
    search.placeholder = "搜索所有番名、短评";
    search.setAttribute("aria-label", search.placeholder);
    const shuffle = button("di-shuffle", "随机一部", () => {
      if (visible.length) open(visible[Math.floor(Math.random() * visible.length)]);
    }, "dice");
    searchBox.append(icon("search"), search);
    actions.append(searchBox, shuffle);
    toolbar.append(tabs, actions);
    const filters = make("div", "di-filters");
    const status = select("观看状态", [["", "全部状态"], ["已看完", "已看完"], ["正在追", "正在追"],
      ["已弃坑", "已弃坑"], ["打算补", "打算补"]], value => {state.status = value; render();});
    const order = select("排列顺序", [["", "日记顺序"], ["score", "评分从高到低"]], value => {
      state.order = value; render();
    });
    filters.append(status, order);
    filterBar.append(seasonsBar, filters);
    const body = make("div", "di-body");
    const feedback = make("span", "di-feedback");
    feedback.setAttribute("role", "status");
    const modal = make("dialog", "di-modal");
    modal.setAttribute("aria-labelledby", "di-work-title");
    target.replaceChildren(toolbar, filterBar, feedback, body, modal);
    let visible = [], active, controller, opener;
    let timer;
    function tell(value) {
      clearTimeout(timer);
      feedback.textContent = value;
      timer = setTimeout(() => { feedback.textContent = ""; }, 3000);
    }
    function clear() {
      state.query = state.status = state.season = state.order = "";
      search.value = status.value = order.value = "";
    }
    for (const [key, text] of Object.entries(labels)) {
      const tab = button("di-tab", text, () => {
        clear();
        state.shelf = key;
        render();
      });
      const count = make("span");
      tab.append(count);
      tabs.append(tab);
      tabMap[key] = {tab, count};
    }
    function updateTabs() {
      for (const [key, {tab, count}] of Object.entries(tabMap)) {
        tab.setAttribute("aria-pressed", String(!state.query && key === state.shelf));
        count.textContent = String(key === "saved" ? favorites.size : items.filter(i => i.shelf === key).length);
      }
    }
    function favorite(item) {
      const btn = button("di-save", "", () => {
        if (favorites.has(item.id)) favorites.delete(item.id);
        else favorites.add(item.id);
        let stored = true;
        try { localStorage.setItem(savedKey, JSON.stringify([...favorites])); }
        catch { stored = false; }
        if (!stored) tell("浏览器未允许保存，收藏只在当前页有效。");
        for (const other of target.querySelectorAll(".di-save")) {
          if (other.dataset.id === item.id) update(other);
        }
        if (!state.query && state.shelf === "saved" && !modal.open) render();
        else updateTabs();
      }, "heart", true);
      function update(node) {
        const yes = favorites.has(item.id);
        node.setAttribute("aria-pressed", String(yes));
        node.title = yes ? "取消收藏" : "收藏到本机";
        node.setAttribute("aria-label", node.title + "《" + item.title + "》");
      }
      btn.dataset.id = item.id;
      update(btn);
      return btn;
    }
    function card(item, showShelf) {
      const el = make("article", "di-card");
      el.id = "anime-card-" + item.id;
      const trigger = button("di-trigger", "查看《" + item.title + "》的评价与短评", () => open(item), null, true);
      trigger.setAttribute("aria-haspopup", "dialog");
      const image = poster(item);
      const stateClass = item.completed ? "done" : item.state === "已弃坑" ? "dropped" : "active";
      image.append(make("span", "di-state " + stateClass, item.state));
      trigger.append(image, make("span", "di-name", item.title));
      const meta = make("div", "di-meta");
      meta.append(score(item), button("di-comment", "短评", () => open(item, true), "chat"));
      if (showShelf) meta.title = item.season || labels[item.shelf];
      el.append(trigger, favorite(item), meta);
      return el;
    }
    function render() {
      updateTabs();
      visible = results(items, state, favorites);
      shuffle.disabled = !visible.length;
      const seasonal = !state.query && state.shelf === "watching";
      seasonsBar.replaceChildren();
      status.hidden = !state.query && ["planned", "recommended"].includes(state.shelf);
      if (state.query) {
        seasonsBar.append(make("span", "", "全站番单 · 找到 " + visible.length + " 部"),
          button("di-reset", "退出搜索", () => {
            state.query = search.value = state.status = status.value = "";
            render();
          }));
      } else if (seasonal) {
        for (const name of ["", ...seasons]) {
          const label = name.replace(/^(\d+)年(\d+)月新番$/, (_, y, m) => y + "." + m.padStart(2, "0"));
          const btn = button("di-season", label || "全部季度", () => {
            state.season = name;
            render();
            [...seasonsBar.children].find(node => node.title === btn.title)?.focus({preventScroll: true});
          });
          btn.title = name || "全部季度";
          btn.setAttribute("aria-label", btn.title);
          btn.setAttribute("aria-pressed", String(state.season === name));
          seasonsBar.append(btn);
        }
      } else if (state.shelf === "recommended") {
        seasonsBar.append(make("span", "", data.recommendedIntro || "看过不止一遍，还想推荐给你的作品。"));
      } else if (state.shelf === "planned") {
        seasonsBar.append(link("推荐一部番 ↗", recommend, "di-recommend"));
      } else {
        seasonsBar.append(make("span", "", "点封面上的爱心，收藏在当前浏览器。"));
      }
      body.replaceChildren();
      if (!visible.length) {
        const empty = make("div", "di-empty");
        const noSaved = !state.query && state.shelf === "saved" && !favorites.size;
        empty.append(icon(noSaved ? "heart" : "search"),
          make("p", "", noSaved ? "还没有收藏的作品" : "没有找到符合条件的作品"),
          button("di-reset", noSaved ? "去看看疯狂推" : "清除筛选", () => {
            clear();
            if (noSaved) state.shelf = "recommended";
            render();
          }));
        body.append(empty);
        return;
      }
      function group(title, works, id) {
        if (!works.length) return;
        const section = make("section", "di-group");
        const heading = make("h2", "di-group-title", title);
        if (id) heading.id = id;
        heading.append(make("span", "", works.length + " 部"));
        const grid = make("div", "di-grid");
        for (const work of works) grid.append(card(work, !seasonal || state.order));
        section.append(heading, grid);
        body.append(section);
      }
      if (seasonal && !state.order) {
        seasons.forEach((season, i) => group(season, visible.filter(a => a.season === season),
          "anime-watching-season-" + keyFor(season, i)));
      } else {
        group(state.query ? "搜索结果" : seasonal && state.season ? state.season :
          ({planned: "待补清单", recommended: "我的心头好", saved: "收藏夹", watching: "正在追"})[state.shelf], visible);
      }
    }
    search.addEventListener("input", () => {
      if (!state.query || !search.value.trim()) state.status = status.value = "";
      state.query = search.value.trim();
      render();
    });
    window.addEventListener("storage", event => {
      if (event.key !== savedKey) return;
      try {
        const saved = JSON.parse(event.newValue || "[]");
        favorites.clear();
        items.forEach(item => { if (saved.includes(item.id)) favorites.add(item.id); });
        if (!modal.open) render();
      } catch { /* ignore corrupt data */ }
    }, {signal});

    function step(amount) {
      if (visible.length < 2) return;
      open(visible[(visible.indexOf(active) + amount + visible.length) % visible.length]);
    }
    function open(item, discuss = false) {
      if (!modal.open) opener = document.activeElement;
      controller?.abort();
      controller = new AbortController();
      active = item;
      const shell = make("div", "di-window");
      const side = make("div", "di-side");
      const art = poster(item, true);
      const detail = make("div", "di-detail");
      const top = make("div", "di-detail-top");
      const meta = [item.season || labels[item.shelf], item.state];
      top.append(make("span", "", [...new Set(meta)].join("   /   ")));
      const prev = button("di-iconbtn", "上一部", () => step(-1), "prev", true);
      const next = button("di-iconbtn", "下一部", () => step(1), "next", true);
      prev.disabled = next.disabled = visible.length < 2;
      const close = button("di-iconbtn di-close", "关闭", () => modal.close(), "close", true);
      top.append(prev, next, close);
      const title = make("h2", "", item.title);
      title.id = "di-work-title";
      const my = make("div", "di-owner");
      const owner = make("div", "di-owner-line");
      owner.append(make("strong", "", "KING桑的观后感"), score(item));
      my.append(owner, make("p", "", item.review || "还没有写下评价。"));
      const links = make("div", "di-detail-links");
      if (item.source) links.append(link("官方视觉图 ↗", item.source));
      const share = button("di-copy", "复制链接", async () => {
        try {
          await navigator.clipboard.writeText(new URL("#anime-work-" + item.id, location.href).href);
          share.textContent = "已复制";
        } catch {
          share.textContent = "请复制地址栏链接";
        }
      }, "link");
      links.append(share, favorite(item));
      side.append(art, links);
      const panel = make("section", "di-talk");
      detail.append(top, title, my, panel);
      shell.append(side, detail);
      modal.replaceChildren(shell);
      if (!modal.open) modal.showModal();
      modal.scrollTop = 0;
      close.focus({preventScroll: true});
      visitorBox(item, panel, controller.signal);
      if (discuss) panel.scrollIntoView({block: "nearest"});
      history.replaceState(history.state, "", "#anime-work-" + item.id);
    }
    modal.addEventListener("click", event => {
      if (event.target === modal) modal.close();
    });
    modal.addEventListener("keydown", event => {
      if (event.target.matches("textarea,input,select") || event.altKey || event.ctrlKey || event.metaKey) return;
      if (["ArrowLeft", "ArrowRight"].includes(event.key)) {
        event.preventDefault();
        step(event.key === "ArrowRight" ? 1 : -1);
      }
    });
    modal.addEventListener("close", () => {
      // The native close event is queued. A different title may already be
      // open, or a pasted deep link may have replaced the previous hash.
      if (modal.open) return;
      controller?.abort();
      modal.replaceChildren();
      if (signal.aborted) return;
      if (location.hash === "#anime-work-" + active?.id) {
        history.replaceState(history.state, "", location.pathname + location.search);
      }
      if (state.shelf === "saved") render();
      if (opener?.isConnected) opener.focus({preventScroll: true});
    });
    window.addEventListener("hashchange", () => {
      const work = items.find(item => location.hash === "#anime-work-" + item.id);
      if (!work) {
        if (modal.open) modal.close();
        return;
      }
      if (!visible.includes(work)) {
        clear();
        state.shelf = work.shelf;
        state.season = work.season;
        render();
      }
      if (!modal.open || work !== active) open(work);
    }, {signal});
    signal.addEventListener("abort", () => {
      clearTimeout(timer);
      controller?.abort();
      if (modal.open) modal.close();
    });
    render();
    if (initial) open(initial);
  }

  async function initialize() {
    lifecycle?.abort();
    lifecycle = new AbortController();
    const {signal} = lifecycle;
    const target = document.getElementById("anime-watchlist");
    if (!target) return;
    try {
      const response = await fetch(new URL("assets/anime/watchlist.json", base), {signal});
      if (!response.ok) throw Error();
      const data = await response.json();
      if (!signal.aborted) diary(target, data, signal);
    } catch (err) {
      if (!signal.aborted) target.replaceChildren(make("p", "di-empty", "日记暂时未能打开，请刷新页面再试一次。"));
    } finally {
      if (!signal.aborted) target.setAttribute("aria-busy", "false");
    }
  }
  if (typeof document$ !== "undefined") document$.subscribe(initialize);
  else initialize();
})();
