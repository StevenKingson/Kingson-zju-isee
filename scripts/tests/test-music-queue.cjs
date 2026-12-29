const assert = require("node:assert/strict");
const MusicQueue = require("../../docs/javascripts/music-queue.js");
const {playlists} = require("../../docs/assets/music/playlist.json");
const library = [
  {id: "a", title: "甲", tracks: [{id:"a1",title:"第一首"}, {id:"a2",title:"第二首"}, {id:"a3",title:"第三首"}]},
  {id: "b", title: "乙", tracks: [{id:"b1",title:"Blue ＳＫＹ",artist:"John"}, {id:"b2",title:"Summer"}]},
];
const stored = new Map();
const read = (key, fallback) => stored.get(key) ?? fallback;
const save = (key, value) => stored.set(key, structuredClone(value));
const make = resume => new MusicQueue(structuredClone(library), read, save, resume);
let q = make();
assert.equal(q.mode, "shuffle");
q.cycleMode();
assert.equal(q.mode, "list");
q.select(q.songs.get("a1"));
assert.deepEqual(q.search("library", "john sky").map(s=>s.id), ["b1"]);
assert.equal(q.search("library", "").length, 3);
q.togglePending("b1");
q.togglePending("b2");
q.togglePending("a3");
q.togglePending("a3");
q.next();
assert.equal(q.current.id, "b1");
q = make(structuredClone(q.snapshot()));
assert.deepEqual(q.pending, ["b2"]);
assert.equal(q.current.id, "b1");
q.next();
assert.equal(q.current.id, "b2");
q.next();
assert.equal(q.current.id, "a2", "resume the source playlist after manual requests");
q.previous();
assert.equal(q.current.id, "b2");
q.next();
assert.equal(q.current.id, "a2");
q.next();
q.next();
assert.equal(q.current.id, "a1", "list wraps");
q.toggleLike("b2");
q.toggleLike("a2");
q.select(q.songs.get("a2"), "liked");
q.next();
assert.equal(q.current.id, "b2");
q = make(structuredClone(q.snapshot()));
assert(q.fromLikes);
assert.deepEqual(q.liked, ["a2", "b2"]);
q.toggleLike("b2");
q.next();
assert.equal(q.current.id, "a2");
q.toggleLike("a2");
assert(!q.fromLikes);
q.switchPlaylist("b");
assert.equal(q.current.id, "b1");
q.cycleMode();
assert.equal(q.mode, "one");
q.next();
assert.equal(q.current.id, "b2", "manual skip still works during repeat-one");
q.cycleMode();
assert.equal(q.mode, "shuffle");
stored.set("tea-music-liked", ["gone","a1","a1"]);
stored.set("tea-music-mode", "invalid");
q = make({id:"deleted", cursor:"gone", pending:["b1","gone","b1"]});
assert(!q.restored);
assert.deepEqual(q.liked, ["a1"]);
assert.deepEqual(q.pending, ["b1"]);
assert.equal(q.mode, "shuffle");
for (const playlist of playlists) {
  const noStore = new MusicQueue([playlist], (_, fallback) => fallback, () => {});
  const heard = new Set([noStore.current.id]);
  for (let i=1;i<playlist.tracks.length;i++) {
    noStore.next();
    heard.add(noStore.current.id);
  }
  assert.equal(heard.size, playlist.tracks.length, "shuffle works without persistent storage");
}
const empty = new MusicQueue([{id:"empty",title:"空",tracks:[]}],read,save);
assert(!empty.current);
console.log("Passed: queue order, previous, cross-playlist return, likes, search, stale storage and shuffle.");
