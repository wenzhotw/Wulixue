# 霧里薛：拳山物靈圖卷

光緒十七年（1891）的木柵與景美溪河谷，一款在瀏覽器裡玩的 3D 探索遊戲。你是一位年輕畫師，潛行靠近住在溪谷裡的物靈，用墨圈把牠們畫進圖卷，一路讀地名碑、認識在地人，最後登上猴山，在黎明畫下大溪之靈「霧里薛」。

「霧里薛」是景美溪的古名。

![標題畫面](docs/title.jpg)

| 渡船頭 | 入夜的參道 |
| --- | --- |
| ![渡船頭](docs/ferry.jpg) | ![入夜](docs/night.jpg) |

## 怎麼玩

不需要安裝套件或打包，但要用網頁伺服器開，直接點兩下 `index.html` 不會動。

```bash
python3 -m http.server 8000
```

然後打開 <http://localhost:8000>。需要連網，因為 three.js（0.180）與字型從 CDN 載入。

| 動作 | 鍵盤滑鼠 | 手機 |
| --- | --- | --- |
| 移動 | WASD 或方向鍵 | 左側拖曳 |
| 看四周 | 滑鼠拖曳 | 右側拖曳 |
| 提筆描繪 | Q 或滑鼠右鍵 | 描 |
| 伏低 | C | 伏 |
| 丟野果 | R | 餌 |
| 跳躍 | 空白鍵 | 跳 |
| 奔跑 | Shift | |
| 圖卷、地圖 | Tab、M | 卷、圖 |

進度存在瀏覽器裡。

## 檔案

| 路徑 | 內容 |
| --- | --- |
| `index.html` | 頁面、樣式與介面 |
| `js/data.js` | 地名碑、物靈、人物、主線與對白，改內容從這裡下手 |
| `js/main.js` | 遊戲流程、操作與存檔 |
| `js/world.js` | 地形、水、植被、天空與光線 |
| `js/actors.js` | 主角、物靈與人物的行為 |
| `js/perf.js` | 效能數據面板 |
| `js/core.js`、`js/ui.js`、`js/audio.js`、`js/boot.js` | 共用工具、介面、聲音、載入 |
| `assets/` | 由 `blender/` 產生的模型與地形，不要手改 |
| `blender/` | 用 Python 寫成的模型與地形產生程式 |

### 重建模型與地形

需要 Python、gcc 與 `pip install bpy numpy scipy opencv-python`。

```bash
cd blender
gcc -O3 -shared -fPIC erode.c -o erode.so -lm
python3 leaves.py    # 樹葉貼圖
python3 env.py       # 建築、植物、道具
python3 chars.py     # 物靈與水牛
python3 mk.py        # 寫入 assets/models.js
python3 terrain.py   # 寫入 assets/terrain.js
```

主角與村民另外由 `blender/human/` 產生，需要再裝 `scikit-image`，並下載人體基礎模型：

```bash
git clone --depth 1 https://github.com/makehumancommunity/mpfb2
export MPFB=$PWD/mpfb2
cd blender/human
python3 build.py hero,ferryman,elder,teawoman,merchant,keeper,farmer,dyer,guide
python3 pack.py ../../assets/humans.js
```

每個人的衣服、年齡、髮型與配色都在 `blender/human/cast.py`。每人有三級精細度，依距離自動切換：主角約 1.8 萬／9 千／3.7 千個三角形，村民約 1.2 萬／5 到 6 千／2 到 3 千。

重建結果會和目前的 `assets/` 有細微差異，例如樹的位置。

## 史料與虛構

地名碑分成「史載」「傳說」「說法不一」三種標記，依據的資料如下。物靈、人物與主線劇情是虛構的；地形是依真實地理簡化與壓縮的示意，不是測繪結果。

- 《臺北市文山區志》卷一土地篇「地名」（文山區公所）
- 《臺北市文山區志》卷尾「大事記」（文山區公所）
- 〈景美溪水運〉BIOS Monthly，關鍵評論網轉載，2016
- 〈景美溪與景美、木柵生活史〉關鍵評論網
- 廖紫均〈木柵鐵觀音的茶味傳承與變遷〉，臺藝大論文集
- 〈木柵指南宮景點史〉政治大學學位論文摘要，2025
- 〈醉夢溪畔生態散策〉聯合報，2026（林淑英導覽）
- 「三貓生態大踏查」與政大校園食蟹獴紀錄，2023至2024
- 交通部觀光署「指南宮」；臺北市校外教學手冊「認識指南宮」

「番仔公館」等舊地名含有當時的歧視用語，遊戲中只為保存地名而照錄，並附說明。

## 素材授權

主角與村民的人體基礎模型來自 [MakeHuman／MPFB](https://github.com/makehumancommunity/mpfb2)，以 CC0 釋出。衣服、頭髮、配件、物靈與場景為本專案自製。

## 目前狀態

- 主線可以從頭玩到結局。
- 還沒有在真的手機上測過效能。想幫忙測：設定裡打開「效能數據」，或在網址後面加 `?perf`，玩 15 分鐘後按「複製數據」。
- 史料還沒有經過專家審訂。
