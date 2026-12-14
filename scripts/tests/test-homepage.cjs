const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { catalog, pool, choose } = require("../../docs/javascripts/homepage.js");
const { albums } = require("../../docs/assets/gallery.json");

const works = catalog(albums);
const homepage = fs.readFileSync(path.resolve(__dirname, "../../docs/index.md"), "utf8");
assert.match(homepage, /<h1><img src="assets\/home\/title-band\.svg"/);
assert.doesNotMatch(homepage, /data-show-titles|title-gallery/);
assert.match(homepage, /<dialog class="art-preferences"[^>]*closedby="any"/);
const photos = Array.from(homepage.matchAll(/data-photo="(\d+)"/g), m => m[1]);
assert.equal(new Set(photos).size, 3);
for (const number of photos) {
  assert(works.some(item => item.src === "assets/artbooks/k-on-2009-2012/" + number + ".jpg"));
}
assert.ok(works.length > 1);
const settei = albums.find(album => album.id === "k-on-settei");
assert.equal(settei.background, false);
assert.deepEqual(settei.images.map(item => item.number), Array.from({length:108}, (_,i) => i + 1));
assert(!works.some(item => item.id === settei.id));
const excluded = settei.id + "/82";
assert.deepEqual(pool(works, { mode: "fixed", fixed: excluded, saved: [excluded] }),
  {mode: "all", saved: [], fixed: null});
assert.equal(works.length, albums.filter(album => album.background !== false)
  .reduce((n, album) => n + album.images.length, 0));
assert.equal(new Set(works.map(art => art.key)).size, works.length);
for (const art of albums.flatMap(album => album.images)) {
  assert.match(art.src, /^assets\/artbooks\//);
  assert.ok(fs.existsSync(path.resolve(__dirname, "../../docs", art.src)), art.src);
}
const [a, b] = works;
const fixed = pool(works, { mode: "fixed", fixed: a.key });
assert.equal(choose(works, fixed), a);
assert.notEqual(choose(works, fixed, a.key), a);
assert.equal(pool(works, { mode: "fixed", fixed: "gone" }).mode, "all");
const saved = pool(works, { mode: "favorites", saved: ["gone", a.key, b.key] });
assert.deepEqual(saved.saved, [a.key, b.key]);
assert.equal(choose(works, saved, a.key), b);
assert.equal(choose(works, saved, b.key), a);
assert.equal(choose(works, pool(works, {mode: "favorites", saved: [a.key]}), a.key), a);
assert.equal(pool(works, { mode: "favorites", saved: ["gone"] }).mode, "all");
assert.equal(pool(works, { mode: "favorites", saved: "bad" }).mode, "all");
console.log("Homepage artwork and preferences OK (" + works.length + " images)");
