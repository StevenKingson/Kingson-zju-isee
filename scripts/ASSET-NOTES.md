# 角色素材说明

本次使用内置 image_gen 工具。原始画集保持不变，生成的透明 PNG 放在 `docs/assets/characters/`。

| 文件 | 参照 | 用途 |
| --- | --- | --- |
| theme-day.png | 210 号底部从左数第二位，举起双手的平泽唯 | 白天主题按钮 |
| theme-night.png | 182 号左侧的平泽唯；210 号的 Q 版比例；242 号左侧的奶油黄条纹睡衣 | 夜晚主题按钮，含配套长裤和左眼哈欠泪珠 |
| pet-150.png … pet-158.png | 对应 150–158 号人物及桌椅 | 课程页陪读角色 |

播放器的五个人物头像直接通过 CSS 从 119、120 号原图定位显示，没有改动画集源文件。

## 陪读互动道具

`docs/assets/characters/props/` 内是手写的 SVG 小道具。吉他、贝斯、鼓与键盘的造型参考画集 016、050、130 号。演奏分工按 214–222 号人物图排列。人物和道具分别显示，位置由 `docs/javascripts/companion.js` 里的 `eyes`、`desk` 和 `play` 按各自原图的百分比标定。动画在 `docs/stylesheets/companion.css` 内控制。

| 角色 | 演奏参考 | 道具 |
| --- | --- | --- |
| 平泽唯 | 214 | guitar.svg |
| 秋山澪 | 215 | mio-bass.svg（左手） |
| 田井中律 | 216 | drums.svg |
| 琴吹紬 | 217 | keyboard.svg |
| 中野梓 | 218 | mustang.svg |
| 真锅和 | 219 | baton.svg（乐谱与指挥棒） |
| 山中佐和子 | 220 | flying-v.svg |
| 平泽忧 | 221 | accordion.svg |
| 铃木纯 | 222 | jun-bass.svg |

五位部员的乐器又参照《轻音资料设定集》文件 015 调整了配色和结构。文件 076 的花边眼罩共用 `mask-club.svg`，唯、律、紬用 `#closed`，澪用 `#open`，梓用画面左睁右闭的 `#wink`。线稿没有配色，网页采用浅粉色。其他四位保留 `mask.svg`。

## 白天图标提示词

Create a transparent-background UI character cutout. Reference image 210.jpg: extract and faithfully redraw ONLY the chibi girl who is SECOND FROM THE LEFT IN THE BOTTOM ROW (short light brown bob hair, Yui, both arms raised, happy closed eyes, light blue T shirt with small donut graphic, dark blue pants and burgundy boots, one knee lifted). Preserve her original cute chibi proportions, cheerful expression, full body, clothing and pose. No striped pink background, no other characters, no cake, no stars, no text, no logo. Single isolated character centered with small even padding, genuine alpha, crisp high quality anime linework. Square canvas.

## 夜晚图标提示词

Generate one full-body CHIBI character PNG on transparent background for a night theme switch icon. Identity reference: the girl on the LEFT in image 182.jpg, Yui with a short chestnut brown bob and two gold hair clips on the side, eyes gently CLOSED with a sleepy yawning open mouth, one arm stretched upward, other hand beside cheek, light blue short-sleeved school shirt with blue bow, dark pleated skirt, dark socks. Style reference: image 210.jpg bottom row second girl from left, match that same large cute head, tiny body, rounded anime chibi proportions and crisp linework. Reinterpret the sleepy pose upright and standing, no other people, no pillow/background, no logo/text, no extra objects. Single isolated full-body centered character, square canvas, evenly padded, true transparency.

## 夜晚图标第二版：242 号睡衣与左眼泪珠

使用内置 image_gen 编辑原夜间图标，242 号仅作为服装参考。旧版保存在 `output/asset-history/theme-night-school.png`，当前使用 `docs/assets/characters/theme-night.png`。角色自身左眼对应画面右侧。

Edit target Image 1 (the existing transparent night-theme chibi Yui icon). Image 2 (242.jpg) is CLOTHING REFERENCE ONLY: use the pajamas worn by the LEFT brown-haired girl, NOT the blonde girl's mint outfit. Preserve Image 1's exact cute chibi identity, short chestnut bob, two gold side hair clips, large head / small body proportions, sleepy closed eyes and yawning open mouth, raised right arm and left hand near cheek, pose, centered full body framing and crisp anime linework. Change ONLY the clothing and add one yawn tear. Replace the school shirt, blue bow, dark skirt, socks and shoes with a cozy full matching pajama set: pale butter-yellow and creamy ivory broad horizontal stripes, long fluffy sleeves, soft hood/collar, mint-green sleeve cuffs, mint drawstrings with small light lavender-pink fluffy pom-poms and mint bunny-silhouette pockets, following the LEFT character's top in 242.jpg. Invent matching loose long pajama trousers in the same cream/yellow striped fabric with mint ankle cuffs, plus simple soft cream house slippers. Keep the pajama costume readable at small icon size. Add ONE clearly visible small glossy pale blue translucent teardrop at the OUTER CORNER OF THE CHARACTER'S OWN LEFT CLOSED EYE (the eye on the VIEWER'S RIGHT), as a yawning tear on the cheek close to that eyelid; do not put it on the opposite eye. No crying expression, preserve yawning expression. Do not add pillows, background, scenery, other people, moons, text, watermark, decorative symbols or floor shadow. Genuine transparent alpha background, square canvas, whole body fully visible with even small padding. Keep existing transparency.

## 九个陪读角色提示词

以下提示词分别使用一次，`{n}` 依次是 150、151、152、153、154、155、156、157、158，每次只提供对应的原图：

Transparent background extraction asset for a website desktop companion. Edit the provided image {n}.jpg. Remove the entire colored polka dot wallpaper, all white dots, top-left K-ON logo and bottom-right copyright text. Retain ONLY the entire original girl with her school desk, chair, schoolbag, book/pencils and all attached accessories, preserving her EXACT face, hairstyle, original drawing, pose, clothing, desk geometry and colors. This is a clean faithful cutout, not a chibi redesign. Center the retained girl and desk ensemble tightly with small padding on a square or portrait transparent canvas. No extra character, no text, no shadows outside the original illustration, genuine alpha transparency. Every desk leg and the full head must be visible.

## 主页与部室（2026-12-13）

标题页的背景按 `docs/assets/gallery.json` 读取站内画集原图，未对原图重绘。标题字标与部室插画分开保存。

内置 image_gen 参考主页概念图生成部室插画。横竖版分别调整白天自然光和夜间吊灯，夜间不挂彩灯。网页使用 `docs/assets/home/` 下的 `room-day.webp`、`room-night.webp`、`mobile-day.webp` 和 `mobile-night.webp`。夜晚的灯芯与暖光由 `docs/stylesheets/homepage.css` 的 `.room-canvas::after` 按吊灯位置叠加。

本地原稿在 `output/home-sandbox/artwork/`。新版沿用暖木色座椅，结合《轻音资料设定集》文件 08、015、082、083 调整文具、部室和乐器。白天保留茶点，夜晚只留洗净的杯碟。横竖版原稿为 `output/home-sandbox/settei/wood-*.png`，生成提示词在同目录 `prompts.md`。

2026-12-14 新增 `docs/assets/artbooks/k-on-settei/`。将用户提供的 108 张 PNG 按原编号转为 WebP，等比缩放至 2600 × 3400 以内，质量 86。原始扫描件保留在本机。`album.json` 中的 `"background": false` 将整本设定集排除在主页候选图片之外。

底图只画空白相页。`docs/index.md` 的 `data-photo` 对应站内《轻音少女》官方画集 2009–2012 的 049（左页）、080（右上）和 112（右下）。进入部室后 `docs/javascripts/homepage.js` 在浏览器中把原图缩小到相纸上，`docs/stylesheets/homepage.css` 的 `.room-photos` 控制透视角度。原画文件保持不变。

### 字标参考

主页采用方案 A「轻音部」的 `title-band.svg`。其余三款备选稿保存在本机 `output/home-sandbox/fixed-title/before/`。

| 字标文件 | 设计参考 |
| --- | --- |
| `title-band.svg` | [TBS《轻音少女！！》](https://www.tbs.co.jp/tbs-ch/item/a0086/) 的朱红色、奶油描边、大小字和错落排布。站内参考图为 `docs/assets/anime/k-on.jpg`。 |
| `title-summer.svg` | [Key《Summer Pockets REFLECTION BLUE》](https://key.visualarts.gr.jp/summer_rb/common/image/sprb_top_logo.png) 的蓝白细线、中心蝶形和双色副标题带。 |
| `title-sea.svg` | [《ATRI》](https://atri-mdm.com/assets/img/top/logo.png) 的大写字形、水面色带、散落的方形高光和上下小字。 |
| `title-album.svg` | 站内官方画集第 214 张的紧排粗体英文、白字红底和小号分行说明。 |

### 主页圆体

主页小字采用[寒蝉全圆体 v3.0](https://github.com/Warren2060/ChillRound) 的本地子集。文件 `tea-room-round.woff` 内部更名为 Tea Room Round，随附上游 `tea-room-round-OFL.txt` 及字库原有的作者信息。没有安装系统字体。原始文件 SHA-256 为 `7dae804b344f7bc1a1c8426b9515e9b54d7baac3e123263d0bae94d0a305a732`。

如需让新增菜单、新歌名的字也使用圆体，可用装有 fontTools 的 Python 运行 `python scripts/build-home-font.py output/home-sandbox/ChillRoundF.ttf output/home-sandbox/ChillRound-LICENSE.txt`。未收录的字符使用系统字体。
