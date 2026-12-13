const assert = require("node:assert/strict");
const {entries, results, stats} = require("../../docs/javascripts/watchlist.js");
const data = require("../../docs/assets/anime/watchlist.json");
const works = entries(data);
const keys = new Set(works.map(item => item.id));
assert.equal(keys.size, works.length);
const saved = new Set(["k-on", "jojo-sbr"]);
const filter = opts => results(works, {shelf:"watching", query:"", ...opts}, saved);
assert.equal(filter({}).length, data.watching.reduce((n, x) => n + x.anime.length, 0));
for (const {season, anime} of data.watching) {
  assert.equal(filter({season}).length, anime.length);
}
assert.deepEqual(filter({shelf:"saved"}).map(item => item.id).sort(), [...saved].sort());
assert.equal(filter({query:"KON永不毕业"})[0].id, "k-on");
assert.ok(filter({query:"ＪｏＪＯ"}).length >= 2);
assert.equal(filter({shelf:"planned"}).length, data.planned.length);
assert.ok(filter({status:"已看完"}).every(item => item.completed));
const ranked = filter({order:"score"}).map(i => i.score ?? -1);
assert.deepEqual(ranked, [...ranked].sort((a,b) => b-a));
assert.deepEqual(stats([]), {mean:"—",count:0,comments:0});
assert.deepEqual(stats([{score:9,text:""}, {score:8,text:"好看"}, {score:null,text:"喜欢"}]),
  {mean:"8.5",count:2,comments:2});
console.log("Diary search, sorting, seasons, favorites, rating and comment totals passed.");
