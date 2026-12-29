/* Song IDs stay stable when the library changes or a queue crosses playlists. */
((global) => {
  "use strict";
  const Shuffle = typeof module !== "undefined" ? require("./music-shuffle.js") : global.TeaMusicShuffle;
  const modes = ["shuffle", "list", "one"];
  const normalize = text => text.normalize("NFKC").toLowerCase();

  class MusicQueue {
    constructor(playlists, read, save, resume) {
      this.read = read;
      this.save = save;
      this.playlists = playlists;
      this.songs = new Map();
      for (const list of playlists) {
        for (const song of list.tracks) {
          song.playlist = list.id;
          song.collection = list.title;
          this.songs.set(song.id, song);
        }
      }
      const valid = ids => [...new Set(Array.isArray(ids) ? ids : [])].filter(id => this.songs.has(id));
      this.liked = valid(read("tea-music-liked", []));
      this.pending = valid(resume?.pending);
      const mode = read("tea-music-mode", "shuffle");
      this.mode = modes.includes(mode) ? mode : "shuffle";
      this.history = [];
      this.bags = new Map();
      const saved = resume?.playlist || read("tea-playlist", "k-on");
      this.playlist = playlists.find(p => p.id === saved && p.tracks.length)
        || playlists.find(p => p.tracks.length) || playlists[0];
      this.fromLikes = Boolean(resume?.fromLikes && this.liked.length);
      this.restored = this.songs.has(resume?.id);
      if (this.restored) {
        this.current = this.songs.get(resume.id);
        this.cursor = resume.cursor ?? resume.id;
      } else {
        this.advance();
      }
    }

    get source() {
      return this.fromLikes ? this.liked.map(id => this.songs.get(id)) : this.playlist.tracks;
    }

    snapshot() {
      return {playlist: this.playlist.id, fromLikes: this.fromLikes, cursor: this.cursor,
        id: this.current?.id, pending: this.pending};
    }

    search(view, query) {
      const terms = normalize(query).trim().split(/\s+/).filter(Boolean);
      if (view === "pending") return this.pending.map(id => this.songs.get(id));
      const rows = view === "liked" ? this.liked.map(id => this.songs.get(id))
        : terms.length ? [...this.songs.values()] : this.playlist.tracks;
      if (!terms.length) return rows;
      return rows.filter(song => {
        const label = normalize([song.title, song.artist, song.collection, song.version].join(" "));
        return terms.every(term => label.includes(term));
      });
    }

    toggleLike(id) {
      if (!this.songs.has(id)) return;
      if (this.liked.includes(id)) this.liked.splice(this.liked.indexOf(id), 1);
      else this.liked.unshift(id);
      if (!this.liked.length) this.fromLikes = false;
      this.save("tea-music-liked", this.liked);
    }

    togglePending(id) {
      if (!this.songs.has(id)) return;
      const at = this.pending.indexOf(id);
      if (at < 0) this.pending.push(id);
      else this.pending.splice(at, 1);
    }

    cycleMode() {
      this.mode = modes[(modes.indexOf(this.mode) + 1) % modes.length];
      this.save("tea-music-mode", this.mode);
    }

    // Each source has its own non-repeating shuffle bag, including liked songs.
    shuffleBag() {
      const key = this.fromLikes ? "tea-music-liked-shuffle" : "tea-shuffle-" + this.playlist.id;
      const bag = new Shuffle(this.source.map(song => song.id), this.bags.get(key) || this.read(key, null));
      const store = () => {
        const snapshot = bag.snapshot();
        this.bags.set(key, snapshot);
        this.save(key, snapshot);
      };
      return {bag, store};
    }

    remember() {
      if (!this.current) return;
      this.history.push({song: this.current, cursor: this.cursor, playlist: this.playlist, fromLikes: this.fromLikes});
      if (this.history.length > 100) this.history.shift();
    }

    select(song, view = "library") {
      this.remember();
      this.pending = this.pending.filter(id => id !== song.id);
      // A queued song is a detour. Continue the previous list after it finishes.
      if (view !== "pending") {
        this.fromLikes = view === "liked";
        if (!this.fromLikes) {
          this.playlist = this.playlists.find(p => p.id === song.playlist);
          this.save("tea-playlist", this.playlist.id);
        }
        this.cursor = song.id;
      }
      this.current = song;
      const {bag, store} = this.shuffleBag();
      bag.consume(song.id);
      store();
    }

    switchPlaylist(id) {
      const list = this.playlists.find(p => p.id === id);
      if (!list?.tracks.length) return;
      this.remember();
      this.playlist = list;
      this.fromLikes = false;
      this.cursor = null;
      this.save("tea-playlist", id);
      this.advance();
    }

    advance() {
      const songs = this.source;
      if (!songs.length) return;
      const {bag, store} = this.shuffleBag();
      if (this.mode === "shuffle") {
        this.current = this.songs.get(bag.next(this.current?.id));
      } else {
        const at = songs.findIndex(s => s.id === this.cursor);
        let next = (at + 1) % songs.length;
        if (songs.length > 1 && songs[next] === this.current) next = (next + 1) % songs.length;
        this.current = songs[next];
        bag.consume(this.current.id);
      }
      this.cursor = this.current.id;
      store();
    }

    next() {
      if (this.pending.length) {
        this.select(this.songs.get(this.pending[0]), "pending");
        return;
      }
      this.remember();
      this.advance();
    }

    previous() {
      const last = this.history.pop();
      if (last) {
        this.current = last.song;
        this.cursor = last.cursor;
        this.playlist = last.playlist;
        this.fromLikes = last.fromLikes && this.liked.length > 0;
        this.save("tea-playlist", this.playlist.id);
      } else {
        const songs = this.source;
        if (!songs.length) return;
        const at = songs.findIndex(s => s.id === this.cursor);
        this.select(songs[(Math.max(at, 0) + songs.length - 1) % songs.length],
          this.fromLikes ? "liked" : "library");
        this.history.pop();
      }
    }
  }
  if (typeof module !== "undefined") module.exports = MusicQueue;
  else global.TeaMusicQueue = MusicQueue;
})(globalThis);
