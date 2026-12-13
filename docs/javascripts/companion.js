/* The character order follows the nine existing pet images (150–158).
 * Artbook page numbers point to the corresponding club performance portraits. */
((global) => {
  "use strict";

  const cast = [
    {
      name: "平泽唯", page: 214, prop: "guitar", mask: "closed", practice: "弹吉他", color: "#ed6e74",
      eyes: [55, 17, 19, 6], desk: [48, 45], play: [53, 43, 79],
      touch: ["嘿嘿，今天也要一起加油哦！", "摸起来像棉花糖吗？", "呜哇，发卡要掉啦！"],
      hello: "带上吉太和笔记本，出发！", sleep: "好像闻到了烤面包的香味……",
      wake: "我醒啦！刚刚练到哪一小节了？", music: "吉太，跟我一起唱吧！",
      tea: "红茶和奶茶，今天可以都喝吗？", cake: "那颗草莓要留到最后吃！",
      time: ["早呀！今天没有睡过头哦。", "带了便当吗？我有蛋卷！", "放学了，先去社团吧！", "这么晚了，吉太也要睡了哦。"],
      study: "《%》……我先把标题写漂亮！", rest: "已经 % 分钟啦，伸个懒腰吧！"
    },
    {
      name: "山中佐和子", page: 220, prop: "flying-v", practice: "弹吉他", color: "#9965ca",
      eyes: [45, 14, 18, -5], desk: [48, 51], play: [48, 43, 76],
      touch: ["上课要叫老师哦。", "哎呀，头发刚整理好呢。", "再来一次，要听我的金属独奏吗？"],
      hello: "点名结束，全员到齐！", sleep: "批完这一本就休息……",
      wake: "上课铃响了？老师一直醒着哦。", music: "音箱开小点，老师只弹八小节！",
      tea: "呼，终于轮到老师的下午茶了。", cake: "这块就当作批卷的奖励吧。",
      time: ["早上好，上课前先伸个懒腰。", "午休也要给自己留座位呀。", "最后一节课，打起精神来！", "夜自习到这里就可以收工啦。"],
      study: "《%》的重点，能用一句话讲给我吗？", rest: "上了 % 分钟课，该课间休息啦。"
    },
    {
      name: "琴吹紬", page: 217, prop: "keyboard", mask: "closed", practice: "弹键盘", color: "#dc639e",
      eyes: [59, 25, 17, -3], desk: [45, 52], play: [51, 48, 78],
      touch: ["好温暖呀。", "我也想试试摸摸头！", "这样好痒呀，呵呵。"],
      hello: "刚好泡了一壶茶，要一起吗？", sleep: "水烧开之前，眯一小会儿……",
      wake: "哎呀，茶泡得正好呢！", music: "给这段旋律加一点和弦吧。",
      tea: "今天是伯爵红茶，闻到佛手柑了吗？", cake: "挑了两块不一样的，我们分着吃吧！",
      time: ["早安，今天泡一壶清淡的茶吧。", "午后的阳光很适合开茶会呢。", "今天的夕阳是蜂蜜的颜色。", "夜里换一杯温牛奶吧。"],
      study: "陪你读《%》，书签夹好啦。", rest: "一起读了 % 分钟，我来续杯吧？"
    },
    {
      name: "平泽忧", page: 221, prop: "accordion", practice: "拉手风琴", color: "#ee9234",
      eyes: [53, 21, 18, -10], desk: [50, 47], play: [53, 46, 49],
      touch: ["诶？谢谢你！", "姐姐也喜欢这样呢。", "等一下，我的发圈松啦！"],
      hello: "铅笔削好啦，可以开始了。", sleep: "明天的便当，要装上……",
      wake: "早……啊，原来才过了一小会儿。", music: "左手伴奏，右手来唱主旋律。",
      tea: "小心烫，我把杯柄转过来啦。", cake: "留一小块带给姐姐吧。",
      time: ["早餐吃过了吗？", "午饭后一起散散步吧。", "晚饭想吃什么呢？", "书桌的小灯我帮你留着。"],
      study: "《%》的笔记，我帮你翻到这一页。", rest: "看了 % 分钟了，喝点水吧？"
    },
    {
      name: "铃木纯", page: 222, prop: "jun-bass", practice: "弹贝斯", color: "#53afc9",
      eyes: [56, 21, 18, -6], desk: [51, 48], play: [53, 46, 78],
      touch: ["卷卷的，手感不错吧？", "不许把两边扎得不一样哦。", "哇！头发要炸开啦！"],
      hello: "今天坐这边，视野真好！", sleep: "再数四拍就起……",
      wake: "慢着，刚才那段低音再来一次！", music: "试一下爵士部新学的走动低音！",
      tea: "有冰的那一杯归我啦。", cake: "哇，轻音部每天都吃这么好吗？",
      time: ["早起第一件事，先把头发梳顺。", "午休要不要听一点爵士？", "放学一起去唱歌吧！", "这个点练贝斯要戴耳机啦。"],
      study: "《%》哪部分最有意思？我也想看。", rest: "都 % 分钟了！站起来活动一下吧。"
    },
    {
      name: "田井中律", page: 216, prop: "drums", mask: "closed", practice: "打鼓", color: "#e9aa15",
      eyes: [51, 19, 18, -5], desk: [51, 46], play: [52, 49, 77],
      touch: ["部长收到鼓励啦！", "这是要跟我对拍吗？", "喂喂，别把我的额头当鼓呀！"],
      hello: "部长宣布，今天也不许掉队！", sleep: "一、二、三……呼……",
      wake: "四！嘿，没错过进拍吧？", music: "预备，一、二、三、四！",
      tea: "部长特批，红茶时间到！", cake: "猜拳决定最后一块归谁吧！",
      time: ["早！今天第一个到的是谁？", "午休也要来段鼓点吗？", "放学啦，社团集合！", "嘘，今晚只敲空气鼓。"],
      study: "攻克《%》！第一题，预备——", rest: "坚持了 % 分钟，部长批准休息！"
    },
    {
      name: "秋山澪", page: 215, prop: "mio-bass", mask: "open", practice: "弹贝斯", color: "#5180c6",
      eyes: [53, 19, 17, -5], desk: [50, 47], play: [50, 42, 82],
      touch: ["谢、谢谢……", "这样我会不好意思的。", "别看我啦……快看书！"],
      hello: "把难的地方圈出来，我们慢慢看。", sleep: "这一句歌词，等醒来再写……",
      wake: "刚才……我没有说梦话吧？", music: "这次从低音开始，听得到吗？",
      tea: "捧着暖暖的茶杯就不紧张了。", cake: "草莓的颜色，像新歌的第一句。",
      time: ["早安，安静的早晨适合背书。", "午休前再检查一遍笔记吧。", "晚霞好漂亮……想记进歌词里。", "太晚就别讲恐怖故事了哦。"],
      study: "《%》先看目录，会更有条理哦。", rest: "读了 % 分钟，看看远处的树吧。"
    },
    {
      name: "真锅和", page: 219, prop: "baton", practice: "练指挥", color: "#86b344",
      eyes: [54, 16, 19, -3], desk: [50, 48], play: [49, 40, 70],
      touch: ["嗯？有事找我吗？", "眼镜有点歪了哦。", "好了，回到今天的计划吧。"],
      hello: "清单在这里，先选一项吧。", sleep: "明天的议程还剩……",
      wake: "嗯，我在。接下来是哪一项？", music: "看指挥，下一小节大家一起进。",
      tea: "茶歇五分钟，我来记时间。", cake: "蛋糕已经按人数切好了哦。",
      time: ["早安，先确认今天的计划吧。", "午休时间，别忘了吃饭。", "傍晚了，回顾一下今天的收获吧。", "没完成的事情可以列进明天的计划。"],
      study: "把《%》拆成几个小目标吧。", rest: "连续读了 % 分钟，先让眼睛休息。"
    },
    {
      name: "中野梓", page: 218, prop: "mustang", mask: "wink", practice: "弹吉他", color: "#42b9aa",
      eyes: [55, 18, 18, 1], desk: [49, 44], play: [51, 43, 75],
      touch: ["前辈，认真一点啦。", "我才没有在撒娇……", "喵……刚刚什么都没说！"],
      hello: "今天要先练习，再开茶会！", sleep: "才没有偷懒……喵……",
      wake: "糟了！今天的练习还没结束！", music: "这段有点快，先慢速练两遍吧。",
      tea: "只喝一杯哦，说好要练习的！", cake: "啊，是草莓蛋糕……那就一小口。",
      time: ["早安，先来一点基本功吧。", "午饭后也别忘了练习哦。", "前辈，今天也要来社团呀。", "太晚了，明天再练也可以啦。"],
      study: "《%》这一节，认真看完再喝茶哦。", rest: "已经练了 % 分钟，休息一下手腕吧。"
    }
  ];

  const pick = items => items[Math.floor(Math.random() * items.length)];
  const actionTypes = ["tea", "cake", "music"];
  function dialogue(actor, hour, course, minutes) {
    const period = hour < 6 || hour >= 22 ? 3 : hour < 11 ? 0 : hour < 16 ? 1 : 2;
    const title = course.length > 14 ? course.slice(0, 13) + "…" : course;
    return [
      actor.hello, actor.time[period],
      ...(title && title !== "课程" ? [actor.study.replace("%", () => title)] : []),
      ...(minutes >= 10 ? [actor.rest.replace("%", String(minutes))] : [])
    ];
  }

  // All times here use the visible course page's monotonic clock, never a wall clock timer.
  class Routine {
    constructor() {
      this.elapsed = 0;
      this.lastAction = "";
      this.start(0);
    }
    start(now) {
      this.lastInput = this.lastTick = now;
      this.lastTouch = -Infinity;
      this.state = "idle";
      this.schedule(now);
    }
    schedule(now) {
      this.next = now + 35000 + Math.random() * 15000;
    }
    input(now) {
      this.lastInput = now;
      if (this.state === "drowsy") {
        this.state = "idle";
        this.schedule(now);
        return true;
      }
      return false;
    }
    tap(now) {
      const asleep = this.state !== "idle";
      this.input(now);
      this.schedule(now);
      if (asleep) {
        this.state = "idle";
        this.lastTouch = -Infinity;
        return "wake";
      }
      this.count = now - this.lastTouch < 1800 ? Math.min(this.count + 1, 2) : 0;
      this.lastTouch = now;
      return ["pat", "shy", "flustered"][this.count];
    }
    tick(now, busy, automatic) {
      const idle = now - this.lastInput;
      if (this.state === "idle" && idle < 60000) this.elapsed += Math.min(now - this.lastTick, 2000);
      this.lastTick = now;
      if (busy || this.state === "sleep") return;
      if (idle >= 75000) return this.state = "sleep";
      if (idle >= 60000 && this.state === "idle") return this.state = "drowsy";
      if (!automatic || idle > 51000 || now < this.next) return;
      this.schedule(now);
      // Alternate conversation and a surprise, without repeating the same activity twice.
      const shouldChat = this.lastAction ? this.lastAction !== "talk" : Math.random() < 0.5;
      if (shouldChat) {
        this.lastAction = "talk";
      } else {
        this.lastAction = this.previousEvent = pick(actionTypes.filter(item => item !== this.previousEvent));
      }
      return this.lastAction;
    }
  }

  function attach({pet, figure, beatLayer, make, url, read, save, onRest}) {
    let actor, course = "", timer, timeout, previousLine = "", lastTrack = "", nextNote = 0;
    const routine = new Routine();
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const automaticKey = "tea-pet-surprises";
    let automatic = read(automaticKey, true) !== false;
    const overlay = make("span", "pet-scene");
    const sparkles = make("span", "pet-sparkles");
    overlay.setAttribute("aria-hidden", "true");
    sparkles.setAttribute("aria-hidden", "true");
    beatLayer.append(overlay);
    pet.append(sparkles);
    const bubble = make("div", "pet-balloon");
    const speaker = make("div", "pet-speaker");
    const sentence = make("div", "pet-sentence");
    const playing = make("div", "pet-track");
    bubble.hidden = true;
    bubble.setAttribute("role", "status");
    bubble.setAttribute("aria-atomic", "true");
    bubble.append(speaker, sentence, playing);
    document.body.append(bubble);

    function position() {
      if (bubble.hidden || pet.hidden) return;
      const box = figure.getBoundingClientRect();
      const head = box.left + actor.eyes[0] * box.width / 100;
      const w = bubble.offsetWidth, h = bubble.offsetHeight;
      const top = Math.max(8, (document.querySelector(".md-header")?.getBoundingClientRect().bottom || 0) + 9);
      const above = box.top - h - 16;
      const below = box.bottom + 14;
      let x = head - w / 2, y = above, side = "above";
      if (above < top) {
        if (below + h + 8 < innerHeight) {
          y = below;
          side = "below";
        } else {
          const left = head > document.documentElement.clientWidth / 2;
          x = left ? box.left - w - 8 : box.right + 8;
          y = box.top + box.height * 0.48;
          side = "beside";
        }
      }
      x = Math.max(8, Math.min(x, document.documentElement.clientWidth - w - 8));
      bubble.style.left = Math.round(x) + "px";
      bubble.style.top = Math.round(Math.max(top, Math.min(y, innerHeight - h - 8))) + "px";
      bubble.style.setProperty("--tail", Math.min(w - 20, Math.max(20, head - x)) + "px");
      bubble.dataset.side = side;
    }
    function dismiss() {
      clearTimeout(timeout);
      bubble.hidden = true;
      playing.textContent = "";
      bubble.classList.remove("is-visible");
    }
    function clear() {
      dismiss();
      overlay.replaceChildren();
      sparkles.replaceChildren();
      delete pet.dataset.action;
      onRest(false);
    }
    function speak(line, label, duration, done) {
      dismiss();
      speaker.textContent = actor.name + (label ? " · " + label : "");
      sentence.textContent = line;
      bubble.hidden = false;
      position();
      bubble.classList.add("is-visible");
      timeout = setTimeout(() => {
        dismiss();
        done?.();
      }, duration);
    }
    // Only local, authored SVGs are used for the animated props.
    function propImage(type) {
      const file = type === "mask" && actor.mask ? "mask-club.svg#" + actor.mask : type + ".svg";
      return 'url("' + url("assets/characters/props/" + file) + '")';
    }
    function prop(type, className) {
      const art = make("span", "pet-prop " + className);
      art.style.backgroundImage = propImage(type);
      overlay.append(art);
      return art;
    }
    function burst(char, kind, x, y, drift, color) {
      if (reduced.matches) return;
      const item = make("span", "pet-particle " + kind, char);
      item.style.left = x + "%";
      item.style.top = y + "%";
      item.style.color = color;
      item.style.setProperty("--drift", drift + "px");
      sparkles.append(item);
      item.addEventListener("animationend", () => item.remove(), {once: true});
      item.addEventListener("animationcancel", () => item.remove(), {once: true});
    }
    function note() {
      const left = Math.random() < 0.5;
      burst(pick(["♫", "♪", "♬"]), "pet-note", left ? 20 : 75, 35 + Math.random() * 10,
        (left ? -1 : 1) * (8 + Math.random() * 18), pick(["#df5789", "#d79022", "#2caa9b", "#8871d7", "#5084d5"]));
    }
    function chat() {
      const lines = dialogue(actor, new Date().getHours(), course, Math.floor(routine.elapsed / 60000));
      previousLine = pick(lines.filter(line => line !== previousLine));
      return previousLine;
    }
    function action(type) {
      if (!timer) return;
      clear();
      // Restart even when a visitor taps repeatedly at the same reaction level.
      if (type === "flustered") void pet.offsetWidth;
      pet.dataset.action = type;
      if (type === "sleep" || type === "drowsy") {
        onRest(true);
        if (type === "sleep") {
          prop("mask", "pet-mask");
          const letters = make("span", "pet-zzz");
          for (const z of "zzZ") letters.append(make("span", "", z));
          overlay.append(letters);
          speak("呼……", "轻点叫醒", 3000);
        } else speak(actor.sleep, "犯困了", 4000);
        return;
      }
      if (type === "tea" || type === "cake") {
        const tray = make("span", "pet-tray");
        const snack = prop(type, "pet-snack");
        tray.append(snack);
        overlay.append(tray);
        if (type === "tea") {
          for (let i = 0; i < 3; i++) snack.append(make("span", "pet-steam"));
        }
        speak(actor[type], type === "tea" ? "红茶时间" : "草莓蛋糕", 6200, clear);
      } else if (type === "music") {
        prop(actor.prop, "pet-instrument");
        const notes = make("span", "pet-phrase");
        for (const symbol of "♪♫♬♪") notes.append(make("span", "", symbol));
        overlay.append(notes);
        speak(actor.music, actor.practice, 7200, clear);
      } else if (type === "talk" || type === "wake") {
        speak(type === "wake" ? actor.wake : chat(), "", 4600, clear);
      } else {
        const marks = {pat: "♥", shy: "♥", flustered: "！"};
        const x = actor.eyes[0];
        burst(marks[type], "pet-heart", x + 15, 20, 12, "#e85280");
        if (type === "shy") {
          burst("♥", "pet-heart", x - 19, 24, -13, "#fa82ad");
          const blush = make("span", "pet-blush");
          overlay.append(blush);
        }
        speak(actor.touch[routine.count], "", 3500, clear);
      }
    }
    function tap() {
      if (timer) action(routine.tap(performance.now()));
    }
    function select(actorIndex) {
      actor = cast[actorIndex];
      const [x, y, width, tilt] = actor.eyes;
      const [deskX, deskY] = actor.desk;
      const [playX, playY, playWidth] = actor.play;
      for (const [key, value] of Object.entries({
        "face-x": x, "face-y": y, "mask-width": width, "table-x": deskX, "table-y": deskY,
        "sip-x": x - deskX, "sip-y": y + 6 - deskY, "play-x": playX, "play-y": playY, "play-width": playWidth
      })) pet.style.setProperty("--" + key, value + "%");
      pet.style.setProperty("--tilt", tilt + "deg");
      pet.style.setProperty("--pet-color", actor.color);
      bubble.style.setProperty("--pet-color", actor.color);
      pet.dataset.instrument = actor.prop;
      previousLine = "";
      clear();
      routine.start(performance.now());
    }
    function activity() {
      if (timer && routine.input(performance.now())) clear();
    }
    function update() {
      clearInterval(timer);
      timer = null;
      clear();
      if (pet.hidden || document.hidden) return;
      routine.start(performance.now());
      timer = setInterval(() => {
        const next = routine.tick(performance.now(), !bubble.hidden || pet.classList.contains("is-dragging"), automatic);
        if (next) action(next);
      }, 1000);
    }
    function activate(title) {
      course = title;
      update();
    }
    function tryAction(type) {
      routine.start(performance.now());
      if (type === "sleep") routine.state = "sleep";
      action(type);
    }
    function track(song) {
      if (!song || song.src === lastTrack) return;
      lastTrack = song.src;
      if (!timer || routine.state !== "idle" || pet.classList.contains("is-dragging")) return;
      if (!bubble.hidden && pet.dataset.action !== "song") {
        // Keep an in-progress interaction intact when the player advances.
        playing.textContent = "♫ " + song.title;
        position();
      } else {
        clear();
        pet.dataset.action = "song";
        speak(song.title, "正在播放", 4200, clear);
      }
    }
    function beat(now, strength) {
      if (!timer || now < nextNote || routine.state !== "idle" || pet.dataset.action === "music") return;
      note();
      nextNote = now + 1000 + (1 - strength) * 600 + Math.random() * 850;
    }
    function stopMusic() {
      playing.textContent = "";
      sparkles.querySelectorAll(".pet-note").forEach(el => el.remove());
      if (pet.dataset.action === "song") clear();
      nextNote = 0;
    }
    for (const name of ["pointerdown", "pointermove", "keydown", "scroll", "wheel"]) {
      document.addEventListener(name, activity, {passive: true, capture: true});
    }
    document.addEventListener("visibilitychange", update);
    global.addEventListener("pagehide", () => { clearInterval(timer); timer = null; clear(); });
    global.addEventListener("pageshow", event => { if (event.persisted) update(); });
    global.addEventListener("resize", position);
    reduced.addEventListener("change", () => sparkles.replaceChildren());
    if (global.ResizeObserver) new ResizeObserver(position).observe(bubble);

    function controls() {
      const wrapper = make("div", "pet-commands");
      const toggle = make("button", "tea-text-button pet-menu-toggle", "互动");
      toggle.type = "button";
      toggle.setAttribute("aria-expanded", "false");
      toggle.setAttribute("aria-controls", "pet-menu");
      const panel = make("div", "pet-menu");
      panel.id = "pet-menu";
      panel.hidden = true;
      const group = make("div", "pet-choices");
      const close = () => {
        toggle.setAttribute("aria-expanded", "false");
        panel.hidden = true;
        panel.style.removeProperty("margin-left");
      };
      const practice = make("span");
      const maskIcon = make("span", "pet-choice-icon");
      for (const [type, text] of [["talk", "说句话"], ["tea", "喝红茶"], ["cake", "吃蛋糕"], ["music", "练乐器"], ["sleep", "打个盹"]]) {
        const button = make("button", "pet-choice");
        button.type = "button";
        button.dataset.try = type;
        const icon = type === "sleep" ? maskIcon : make("span", "pet-choice-icon");
        icon.setAttribute("aria-hidden", "true");
        if (type !== "sleep") icon.style.backgroundImage = propImage(type === "talk" ? "heart" : type);
        button.append(icon, type === "music" ? practice : make("span", "", text));
        button.addEventListener("click", () => {
          close();
          toggle.focus({preventScroll: true});
          tryAction(type);
        });
        group.append(button);
      }
      const label = make("label", "pet-auto");
      const checkbox = make("input");
      checkbox.type = "checkbox";
      checkbox.checked = automatic;
      checkbox.addEventListener("change", () => {
        automatic = checkbox.checked;
        save(automaticKey, automatic);
        routine.schedule(performance.now());
      });
      label.append(checkbox, "偶尔主动聊天和活动");
      panel.append(group, label);
      wrapper.append(toggle, panel);
      toggle.addEventListener("click", () => {
        if (!panel.hidden) return close();
        practice.textContent = actor.practice;
        maskIcon.style.backgroundImage = propImage("mask");
        toggle.setAttribute("aria-expanded", "true");
        panel.hidden = false;
        adjustMenu(panel);
      });
      wrapper.addEventListener("keydown", event => {
        if (event.key === "Escape") { close(); toggle.focus(); }
      });
      wrapper.addEventListener("focusout", event => {
        if (event.relatedTarget && !wrapper.contains(event.relatedTarget)) close();
      });
      return wrapper;
    }
    function adjustMenu(panel) {
      if (!panel || panel.hidden) return;
      panel.style.removeProperty("margin-left");
      const rect = panel.getBoundingClientRect();
      const overflow = Math.min(0, document.documentElement.clientWidth - rect.right - 8);
      panel.style.marginLeft = Math.max(overflow, 8 - rect.left) + "px";
    }
    global.addEventListener("resize", () => adjustMenu(document.getElementById("pet-menu")));
    document.addEventListener("pointerdown", event => {
      const open = document.querySelector(".pet-menu-toggle[aria-expanded='true']");
      if (open && !open.parentElement.contains(event.target)) open.click();
    }, {passive: true});
    return { activate, select, tap, tryAction, controls, update, track, beat, stopMusic, position };
  }

  const api = {cast, dialogue, Routine, attach};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else global.TeaCompanion = api;
})(typeof window === "undefined" ? globalThis : window);
