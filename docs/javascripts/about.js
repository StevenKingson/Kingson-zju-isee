(() => {
  "use strict";
  if (window.teaAbout) return;
  window.teaAbout = true;
  let events;
  function initialize() {
    events?.abort();
    events = new AbortController();
    const { signal } = events;
    const hero = document.querySelector(".about-hero");
    const notes = document.querySelector(".about-notes");
    if (!hero || !notes) return;
    const deck = hero.parentElement;
    const dialog = document.getElementById("wechat-contact");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let active;
    let distance = 0, lastWheel = 0, lockedUntil = 0;
    let swipe;

    function flip(to, updateUrl = true) {
      if (active === to) return;
      const first = !active;
      if (!first) deck.classList.add("about-can-turn");
      const wasFocused = active?.contains(document.activeElement);
      active = to;
      distance = 0;
      swipe = null;
      if (!first) lockedUntil = performance.now() + (reduced.matches ? 180 : 550);
      hero.inert = active !== hero;
      notes.inert = active !== notes;
      deck.dataset.aboutFace = active === hero ? "cover" : "story";
      active.scrollTop = 0;
      if (wasFocused) active.focus({ preventScroll: true });
      if (updateUrl) {
        const address = new URL(location.href);
        address.hash = active === notes ? "about-story" : "";
        history.replaceState(history.state, "", address);
      }
    }

    function fromHash() {
      const target = document.getElementById(location.hash.slice(1));
      flip(notes.contains(target) ? notes : hero, false);
    }
    fromHash();
    window.addEventListener("hashchange", fromHash, { signal });
    for (const link of deck.querySelectorAll(".about-scroll")) {
      link.addEventListener("click", event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        flip(link.hash === "#about-story" ? notes : hero);
      }, { signal });
    }

    // Let the current face scroll normally. A turn can only start at its edge.
    function atEdge() {
      return active === hero
        ? active.scrollTop + active.clientHeight >= active.scrollHeight - 2
        : active.scrollTop <= 1;
    }
    function blocked() {
      return dialog.open || performance.now() < lockedUntil ||
        document.querySelector('#__search:checked, #__drawer:checked, #tea-music-panel:not([hidden])');
    }
    const direction = () => active === hero ? 1 : -1;
    const turn = () => flip(active === hero ? notes : hero);
    deck.addEventListener("wheel", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.defaultPrevented ||
          Math.abs(event.deltaX) > Math.abs(event.deltaY) || blocked()) return;
      const delta = event.deltaY * direction();
      if (!atEdge() || delta <= 0) {
        distance = 0;
        return;
      }
      if (event.cancelable) event.preventDefault();
      const now = performance.now();
      if (now - lastWheel > 380) distance = 0;
      lastWheel = now;
      const unit = event.deltaMode === 1 ? 20 : event.deltaMode === 2 ? active.clientHeight : 1;
      distance += delta * unit;
      if (distance >= 100) turn();
    }, { signal, passive: false });

    const touch = { signal, passive: true };
    deck.addEventListener("touchstart", event => {
      swipe = !blocked() && atEdge() && event.touches.length === 1 ? event.touches[0] : null;
    }, touch);
    deck.addEventListener("touchcancel", () => { swipe = null; }, touch);
    deck.addEventListener("touchend", event => {
      const start = swipe;
      swipe = null;
      if (!start || event.touches.length || blocked() || !atEdge()) return;
      const end = event.changedTouches[0];
      const dy = (start.clientY - end.clientY) * direction();
      if (dy > 52 && dy > Math.abs(start.clientX - end.clientX)) turn();
    }, touch);

    document.addEventListener("keydown", event => {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || blocked()) return;
      if (event.target !== document.body && !active.contains(event.target)) return;
      if (event.target.closest("button, input, textarea, select, [contenteditable]")) return;
      const down = ["PageDown", "ArrowDown"].includes(event.key) || (event.key === " " && !event.shiftKey);
      const up = ["PageUp", "ArrowUp"].includes(event.key) || (event.key === " " && event.shiftKey);
      if (!down && !up) return;
      event.preventDefault();
      if (atEdge() && down === (active === hero)) {
        if (!event.repeat) turn();
      } else {
        active.scrollBy(0, (down ? 1 : -1) * (event.key.startsWith("Arrow") ? 50 : active.clientHeight * .85));
      }
    }, { signal });
    const button = hero.querySelector(".about-wechat-button");
    button.addEventListener("click", () => dialog.showModal(), { signal });
    dialog.querySelector(".about-dialog-close").addEventListener("click", () => dialog.close(), { signal });
    dialog.addEventListener("click", (event) => {
      if (event.target !== dialog) return;
      const box = dialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
    }, { signal });
    signal.addEventListener("abort", () => { if (dialog.open) dialog.close(); }, { once: true });
  }
  if (typeof document$ !== "undefined") document$.subscribe(initialize);
  else initialize();
})();
