/* One timed view of the shared audio element. No separate playback clock. */
(() => {
  "use strict";

  function activeCue(cues, milliseconds) {
    let start = 0, end = cues.length;
    while (start < end) {
      const mid = (start + end) >>> 1;
      if (cues[mid][0] <= milliseconds) start = mid + 1;
      else end = mid;
    }
    return start - 1;
  }

  if (typeof module !== "undefined") { module.exports = activeCue; return; }

  window.TeaMusicLyrics = ({panel, audio, seekTo, make, time}) => {
    const pane = panel.querySelector(".music-lyrics");
    const scroll = pane.querySelector(".music-lyrics-scroll");
    const follow = pane.querySelector(".music-lyrics-follow");
    const toggle = panel.querySelector(".music-lyrics-toggle");
    const preference = "tea-music-translation";
    let bilingual = true;
    try { bilingual = localStorage.getItem(preference) !== "off"; } catch {}
    function applyTranslation() {
      pane.classList.toggle("music-original-only", !bilingual);
      toggle.setAttribute("aria-pressed", String(bilingual));
      toggle.title = bilingual ? "隐藏中文译文" : "显示中文译文";
    }
    applyTranslation();
    toggle.addEventListener("click", () => {
      bilingual = !bilingual;
      applyTranslation();
      try { localStorage.setItem(preference, bilingual ? "on" : "off"); } catch {}
      resume();
    });
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let source, cues, active, timer;

    function center(smooth = false) {
      let row = scroll.children[active] || scroll.firstElementChild;
      if (row?.hidden) row = row.previousElementSibling;
      if (!row || !follow.hidden || !scroll.clientHeight) return;
      scroll.scrollTo({
        top: row.offsetTop + row.offsetHeight / 2 - scroll.clientHeight * .45,
        behavior: smooth && !reduced.matches ? "smooth" : "instant"
      });
    }

    function update(seconds) {
      if (!cues || !panel.open || !Number.isFinite(seconds)) return;
      clearTimeout(timer);
      const ms = Math.round(seconds * 1000);
      const index = activeCue(cues, ms);
      if (active !== index) {
        scroll.children[active]?.removeAttribute("aria-current");
        const row = scroll.children[index];
        if (row && !row.hidden) row.setAttribute("aria-current", "time");
        const step = active !== null && index === active + 1 && !audio.seeking;
        active = index;
        center(step);
      }
      // Native timeupdate can arrive a quarter second late. Check the next
      // boundary against the audio clock even between two media events.
      const next = cues[index + 1];
      if (next && !audio.paused && !audio.seeking && audio.readyState >= 2) {
        timer = setTimeout(() => update(audio.currentTime), Math.max(40, (next[0] - ms) / audio.playbackRate));
      }
    }

    function resume() {
      follow.hidden = true;
      center();
    }

    function show(lines) {
      if (!lines?.length) {
        if (!cues) return;
        clearTimeout(timer);
        pane.hidden = true;
        toggle.hidden = true;
        cues = source = null;
        scroll.replaceChildren();
        return;
      }
      if (source === lines) return;
      source = lines;
      cues = lines[0][0] >= 4000 ? [[0, ""], ...lines] : lines;
      active = null;
      follow.hidden = true;
      pane.hidden = false;
      toggle.hidden = !lines.some(line => line[2]);
      const rows = cues.map(([ms, text, translation], index) => {
        if (!text) {
          const next = cues[index + 1];
          const gap = make("div", "music-lyric-gap", !index ? "前奏" : next ? "间奏" : "尾奏");
          // A short rest releases the highlight without adding a visible empty row.
          gap.hidden = Boolean(next && next[0] - ms < 4000);
          return gap;
        }
        const row = make("button", "music-lyric-line", text);
        if (translation) row.append(make("small", "music-lyric-translation", translation));
        row.title = "跳到 " + time(ms / 1000);
        row.tabIndex = -1;
        function jump() {
          if (source !== lines) return;
          follow.hidden = true;
          seekTo(ms / 1000);
          update(ms / 1000);
          center();
        }
        row.addEventListener("click", () => {
          if (Number.isFinite(audio.duration)) jump();
          else audio.addEventListener("loadedmetadata", jump, {once: true});
        });
        return row;
      });
      scroll.replaceChildren(...rows);
      update(audio.currentTime);
    }

    function browse() { follow.hidden = false; }
    scroll.addEventListener("wheel", browse, {passive: true});
    scroll.addEventListener("touchmove", browse, {passive: true});
    scroll.addEventListener("keydown", event => {
      if (["Home", "End", "PageUp", "PageDown"].includes(event.key)) return browse();
      const direction = {ArrowUp: -1, ArrowDown: 1}[event.key];
      if (!direction) return;
      const buttons = [...scroll.querySelectorAll("button")];
      const selected = event.target === scroll ? scroll.children[Math.max(active, 0)] : event.target;
      const current = buttons.indexOf(selected);
      const next = current < 0 ? buttons.find(b => b.offsetTop >= selected.offsetTop) || buttons.at(-1)
        : buttons[Math.max(0, Math.min(current + direction, buttons.length - 1))];
      event.preventDefault();
      browse();
      next.focus({preventScroll: true});
      scroll.scrollTop = next.offsetTop + next.offsetHeight / 2 - scroll.clientHeight / 2;
    });
    follow.addEventListener("click", resume);
    audio.addEventListener("seeking", () => { if (cues) resume(); });
    audio.addEventListener("seeked", () => update(audio.currentTime));
    audio.addEventListener("pause", () => clearTimeout(timer));
    panel.addEventListener("close", () => show(null));
    new ResizeObserver(() => center()).observe(scroll);
    return {show, update};
  };
})();
