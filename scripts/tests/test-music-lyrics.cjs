const assert = require("node:assert/strict");
const activeCue = require("../../docs/javascripts/music-lyrics.js");

const cues = [[793, "A"], [3604, "B"], [6979, ""], [10237, "C"]];
for (const [ms, index] of [[0, -1], [792, -1], [793, 0], [3603, 0], [3604, 1],
  [6979, 2], [10000, 2], [10237, 3], [20000, 3], [1100, 0], [0, -1]]) {
  assert.equal(activeCue(cues, ms), index, "cue at " + ms + " ms");
}
assert.equal(activeCue([], 500), -1);
console.log("Passed: lyric timestamps, intro, rest, forward/backward seeking and replay.");
