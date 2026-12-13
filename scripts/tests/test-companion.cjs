const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {Routine, cast, dialogue} = require("../../docs/javascripts/companion.js");

assert.equal(cast.length, 9);
assert.deepEqual(cast.map(actor => actor.page).sort(), [214,215,216,217,218,219,220,221,222]);
assert.equal(new Set(cast.map(item => item.prop)).size, 9);
const art = path.resolve(__dirname, "../../docs/assets/characters");
const masks = {平泽唯: "closed", 田井中律: "closed", 琴吹紬: "closed", 秋山澪: "open", 中野梓: "wink"};
const clubMask = fs.readFileSync(path.join(art, "props", "mask-club.svg"), "utf8");
assert(fs.existsSync(path.join(art, "props", "mask.svg")));
for (const [n, actor] of cast.entries()) {
  assert.equal(actor.mask, masks[actor.name], actor.name + " sleep mask");
  if (actor.mask) assert(clubMask.includes('id="' + actor.mask + '"'));
  assert(fs.existsSync(path.join(art, "pet-" + (150+n) + ".png")));
  assert(fs.existsSync(path.join(art, "props", actor.prop + ".svg")));
  assert.equal(new Set(actor.touch).size, 3);
  for (const field of ["music", "wake", "sleep", "tea", "cake", "hello"]) {
    assert(actor[field], actor.name + " missing " + field);
  }
  for (const [hour, expected] of [[0,3], [6,0], [10,0], [11,1], [16,2], [21,2], [22,3]]) {
    const options = dialogue(actor, hour, "电路原理", 10);
    assert.equal(options[1], actor.time[expected]);
    assert(options[2].includes("电路原理"));
    assert(options[3].includes("10"));
    assert.equal(dialogue(actor, hour, "课程", 9).length, 2);
  }
}
const r = new Routine();
assert.equal(r.tap(1), "pat");
assert.equal(r.tap(501), "shy");
assert.equal(r.tap(999), "flustered");
assert.equal(r.tap(1200), "flustered");
assert.equal(r.tap(3501), "pat");
r.start(0);
assert.equal(r.tick(59999, false, false), undefined);
assert.equal(r.tick(60000, false, true), "drowsy");
assert.equal(r.input(69000), true, "Movement cancels a doze");
assert.equal(r.tick(75000, false, false), undefined);
assert.equal(r.tick(129000, false, false), "drowsy");
assert.equal(r.tick(144000, false, false), "sleep");
assert.equal(r.input(145000), false, "A sleeping companion waits for a tap");
assert.equal(r.tick(195000, false, true), undefined);
assert.equal(r.tap(195001), "wake");
assert.equal(r.tap(195002), "pat");
r.start(300000);
assert.equal(r.tick(350000, true, true), undefined, "Never override manual interactions");
assert.equal(r.tick(350001, false, false), undefined, "Quiet mode");
assert.equal(r.tick(371000, true, false), undefined);
assert.equal(r.tick(380000, false, false), "sleep", "Skipped frames still lead to sleep");
r.start(400000);
let prev, lastActivity;
for (let n = 0; n < 40; n++) {
  const now = r.next + 1;
  r.input(now);
  const next = r.tick(now, false, true);
  assert(["tea","cake","music","talk"].includes(next));
  assert.notEqual(next, prev);
  if (next !== "talk") {
    assert.notEqual(lastActivity, next);
    lastActivity = next;
  }
  prev = next;
  assert(r.next >= now + 35000 && r.next <= now + 50000);
}
const clock = new Routine();
for (let t = 1000; t <= 60000; t += 1000) {
  if (t % 30000 === 0) clock.input(t);
  clock.tick(t, false, false);
}
assert.equal(clock.elapsed, 60000);
clock.start(960000);
clock.tick(961000, false, false);
assert.equal(clock.elapsed, 61000, "No credit for background tabs");
console.log("Passed: 9 companions, artwork, contextual replies, pat streak, idle, sleep and surprise timing.");
