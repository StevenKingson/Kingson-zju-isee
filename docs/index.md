---
title: 主页
hide:
  - navigation
  - toc
---

<div class="tea-stage" data-scene="title">
  <section class="title-screen" aria-label="放课后茶会">
    <div class="title-art" aria-hidden="true">
      <div class="art-plane"></div>
      <div class="art-plane"></div>
    </div>
    <h1><img src="assets/home/title-band.svg" alt="KING桑の放课后茶会" width="660" height="300" fetchpriority="high"></h1>
    <nav class="title-menu" aria-label="主页导航">
      <button type="button" class="room-entry" data-enter><span data-icon="door"></span>进入部室<span data-icon="arrow"></span></button>
      <a href="course/">课程笔记</a>
      <a href="acg/">ACG宝库</a>
      <a href="desk/">阅读书签</a>
      <a href="guestbook/">留言板</a>
      <a href="friends/">友链</a>
      <a href="about/">关于</a>
    </nav>
    <div class="art-controls" role="group" aria-label="画集背景">
      <button type="button" id="change-background" data-icon="shuffle" aria-label="随机换一张背景" title="随机换一张背景" disabled></button>
      <button type="button" data-star data-icon="heart" aria-label="收藏当前背景" title="收藏当前背景" aria-pressed="false" disabled></button>
      <button type="button" data-full data-icon="expand" aria-label="全屏赏图" title="全屏赏图" disabled></button>
      <a id="background-source" href="acg/gallery/" title="在画集中查看原图">画集</a>
      <button type="button" data-options data-icon="options" aria-label="背景偏好与收藏" title="背景偏好与收藏" aria-haspopup="dialog" disabled></button>
    </div>
    <a class="home-log" href="changelog/">更新日志<span data-icon="external"></span></a>
  </section>
  <section class="club-screen" aria-label="轻音部室" inert>
    <div class="room-canvas">
      <div class="room-photos" aria-hidden="true">
        <canvas class="photo-rice" data-photo="049" width="320" height="180"></canvas>
        <canvas class="photo-friends" data-photo="080" width="320" height="180"></canvas>
        <canvas class="photo-stage" data-photo="112" width="320" height="180"></canvas>
      </div>
      <a class="room-spot spot-tv" href="acg/diary/"><span>追番日记</span></a>
      <a class="room-spot spot-board" href="changelog/"><span>更新日志</span></a>
      <a class="room-spot spot-books" href="course/"><span>课程笔记</span></a>
      <a class="room-spot spot-cup" href="about/"><span>关于</span></a>
      <a class="room-spot spot-album" href="acg/gallery/"><span>轻音画集</span></a>
      <button type="button" class="room-spot spot-guitar" data-home-playlist aria-controls="tea-music-panel" aria-expanded="false"><span>音乐播放</span></button>
    </div>
    <button class="home-glass room-return" data-leave type="button"><span data-icon="back"></span>返回标题</button>
    <nav class="room-links" aria-label="部室快捷入口"><a href="desk/">阅读书签</a><a href="friends/">友链</a><a href="guestbook/">留言板</a></nav>
  </section>
  <div class="home-weather" aria-hidden="true"></div>
  <div class="stage-corner">
    <button type="button" class="home-glass" data-search data-icon="search" aria-label="搜索本站" title="搜索本站"></button>
    <button type="button" class="home-glass" data-scheme aria-label="切换主题"></button>
  </div>
  <section class="home-player" aria-label="背景音乐">
    <button type="button" class="player-disc" data-home-playlist aria-label="打开歌曲目录" title="打开歌曲目录" aria-controls="tea-music-panel" aria-expanded="false"></button>
    <button type="button" class="player-title" data-home-playlist aria-controls="tea-music-panel" aria-expanded="false">歌曲目录</button>
    <span class="player-bands" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></span>
    <button type="button" data-prev data-icon="prev" aria-label="上一首" title="上一首" disabled></button>
    <button type="button" data-play aria-label="播放背景音乐" disabled><span data-icon="play"></span><span data-icon="pause"></span></button>
    <button type="button" data-next data-icon="next" aria-label="随机下一首" title="随机下一首" disabled></button>
    <input type="range" min="0" max="1000" value="0" class="player-seek" aria-label="播放进度" disabled>
  </section>
  <div class="home-status" role="status" id="background-status"></div>
  <dialog class="art-preferences" aria-labelledby="art-settings-title" closedby="any">
    <div class="art-heading"><strong id="art-settings-title">背景与收藏</strong><button type="button" data-dismiss data-icon="close" aria-label="关闭背景偏好"></button></div>
    <fieldset><legend>下次打开主页时</legend>
      <label><input type="radio" name="wallpaper" value="all" checked>从全部背景插图随机选取</label>
      <label><input type="radio" name="wallpaper" value="favorites">只从收藏中随机选取</label>
      <label><input type="radio" name="wallpaper" value="fixed">固定当前图片</label>
    </fieldset>
    <div class="saved-title">我的收藏</div>
    <div class="saved-art"></div>
  </dialog>
  <div class="art-viewer" role="dialog" aria-modal="true" aria-label="全屏赏图" hidden>
    <img alt="当前画集原图">
    <button type="button" data-close-full data-icon="close" class="home-glass" aria-label="退出赏图" title="退出赏图"></button>
  </div>
</div>
