# 霧里薛：拳山物靈圖卷

光緒十七年（1891）的木柵與景美溪河谷，一款在瀏覽器裡玩的 3D 探索遊戲。你是一位年輕畫師，潛行靠近住在溪谷裡的物靈，用墨圈把牠們畫進圖卷，一路讀地名碑、認識在地人，最後登上猴山，在黎明畫下沒有名字的大溪之靈。

「霧里薛」（史料多寫成「霧裡薛」）在清代的契約和地圖上，是這一帶的山、埔和溪的名字，很可能也是平埔族群一個社的名字。

![標題畫面](docs/title.jpg)

| 渡船頭 | 入夜的指南宮 |
| --- | --- |
| ![渡船頭](docs/ferry.jpg) | ![入夜](docs/night.jpg) |
| 水田 | 挑茶下山 |
| ![水田](docs/paddy.jpg) | ![挑茶](docs/porter.jpg) |

![十位人物](docs/cast.jpg)

## 怎麼玩

不需要安裝套件或打包，但要用網頁伺服器開，直接點兩下 `index.html` 不會動。

```bash
python3 -m http.server 8000
```

然後打開 <http://localhost:8000>。需要連網，因為 three.js（0.180）與字型從 CDN 載入。瀏覽器要 Safari 16.4、Chrome 89、Firefox 108 以上。

| 動作 | 鍵盤滑鼠 | 手機 |
| --- | --- | --- |
| 移動 | WASD 或方向鍵 | 左側拖曳 |
| 看四周 | 滑鼠拖曳 | 右側拖曳 |
| 提筆描繪 | Q 或滑鼠右鍵 | 描 |
| 伏低 | C | 伏 |
| 丟野果 | R | 餌 |
| 說話、讀碑、摘果、歇腳 | E | 畫面中間的按鈕 |
| 跳躍 | 空白鍵 | 跳 |
| 奔跑 | Shift | 跑 |
| 翻滾閃避 | X | 閃 |
| 圖卷、地圖 | Tab、M | 卷、圖 |
| 留影（收起介面、換姿勢） | P，數字鍵 1 到 4 換姿勢 | 設定裡的「留影模式」 |

進度存在瀏覽器裡。標題畫面可以選少女或少年畫師。

描繪的訣竅：沒被發現時畫得快，從背後畫最快。提筆時，擋在你和目標之間的草會自己讓開。甲籬會衝撞，看牠低頭就翻滾閃開，牠撞空會暈一下，那時最好畫。

山谷裡另有五隻「老靈」，體型特別大，會主動衝撞，要閃開再下筆，三筆才入卷。每收一隻，往後下筆就快一些，見過的會標在地圖上。

偶爾會下雨。雨聲蓋過腳步聲，物靈比較不會發現你。

## 檔案

| 路徑 | 內容 |
| --- | --- |
| `index.html` | 頁面、樣式與介面 |
| `js/data.js` | 地名碑、物靈、人物、主線與對白，改內容從這裡下手 |
| `js/main.js` | 遊戲流程、鏡頭、描繪、任務與存檔 |
| `js/ui.js`、`js/audio.js` | 介面；全部即時合成的聲音 |
| `js/hero.js`、`js/human.js`、`js/anim.js`、`js/stance.js` | 主角；人物的材質、精細度與表情；走跑與關節；站姿與手勢 |
| `js/npc.js`、`js/walkers.js` | 村民；路上挑茶、挑水的人 |
| `js/spirits.js`、`js/critters.js`、`js/fauna.js`、`js/beast.js`、`js/dragon.js` | 物靈與野生鳥獸；雞、狗、豬；動物的步態與姿勢；動物模型；大溪之靈 |
| `js/tales.js`、`js/ink.js` | 「聽來的圖」：別人口述、畫師在原地照著畫；墨線、墨山、留白的畫法 |
| `js/layout.js`、`js/places.js`、`js/yard.js`、`js/paths.js` | 聚落在地圖上的位置；房屋與公共物件；生活器物；山路 |
| `js/terrain.js`、`js/land.js`、`js/water.js`、`js/sky.js` | 地形；河道、碰撞與可走的平台；溪流與瀑布；天空、時辰與霧 |
| `js/plants.js`、`js/flora.js`、`js/leaf.js`、`js/grass.js`、`js/life.js` | 植物擺在哪裡；長什麼樣子；葉片材質；草；白鷺、蝴蝶、漣漪 |
| `js/groundcache.js`、`js/groundpaint.js`、`js/groundbrush.js` | 地面快取，見「效能」 |
| `js/sets.js`、`js/impostor.js`、`js/occlude.js`、`js/batch.js`、`js/matrices.js` | 樹與器物的剔除、遠景替身、合批，見「效能」 |
| `js/shadow.js`、`js/casters.js`、`js/blobs.js` | 影子快取、誰會投影、腳下的淡影 |
| `js/upscale.js`、`js/pace.js`、`js/device.js` | 低解析度放大、穩定幀率、第一次進來時挑畫質 |
| `js/boot.js`、`js/loader.js`、`js/worker-decode.js`、`js/geo.js`、`js/skins.js`、`js/stream.js`、`js/warm.js` | 載入：下載與解碼在背景執行緒，依遠近分批，失敗會重試 |
| `js/perf.js`、`js/bench.js` | 效能數據面板、測速 |
| `js/core.js`、`js/mat.js`、`js/env.js`、`js/build.js`、`js/trodden.js` | 共用工具；貼圖與材質；取用模型；常有人走、草比較矮的地方 |
| `js/keep.js`、`js/type.js` | 設定與存檔放在哪裡；畫在碑、匾額、地圖上的字，等字型到了再畫一次 |
| `js/gate.js`、`js/more.js` | 還沒請族人看過的內容的開關；公開版不附那些內容 |
| `assets/` | 由 `blender/` 產生的模型與地形，不要手改。遊戲只下載 `assets/pack/` |
| `manifest.webmanifest`、`assets/icon/` | 加到手機主畫面時的名稱與圖示 |
| `blender/` | 用 Python 寫成的模型與地形產生程式。建築由 `arch.py`（基本形）、`parts.py`（零件）、`houses.py`（房屋）、`yard.py`（生活器物）、`works.py`（橋、碼頭、碑）、`trees.py`（樹）組成，`env.py` 把它們全部建出來 |
| `docs/考據.md` | 每樣東西的依據、可信度與取捨 |

## 效能

手機和電腦跑的是同一份檔案，差別只在畫質檔位（順暢、標準、精緻）。下面這些做法是為這個遊戲寫的，細節在各檔開頭的說明。改畫面之前先看過，免得把省下來的又花回去。

| 標準畫質，手機橫向 844×390，九個地點平均 | 改版前 | 現在 |
| --- | --- | --- |
| 每張畫面的繪製次數 | 146 | 65 |
| 每張畫面的頂點 | 98.5 萬 | 22.9 萬 |
| 每張畫面為了影子再算的頂點 | 13.2 萬 | 0.6 萬 |
| 每個像素讀幾次貼圖 | 27 | 10.9 |
| 進遊戲前要下載的資料 | 6.6 MB | 2.6 MB（手機），其餘邊玩邊載 |
| 佔用的顯示卡記憶體 | 105 MB | 142 MB（手機） |

這些是在沒有顯示卡的電腦上數出來的工作量，不是幀率。真手機跑幾幀，要靠設定裡的「測速」回報。記憶體變多，是因為把畫好的地面和樹存起來，換每張畫面少做事。

- **地面畫一次就存起來**：泥土、小路、落葉、田埂的筆觸很花時間。玩家走近時才畫進一組以他為中心的分層貼圖，之後每個像素只讀一兩次；往前走，只補新露出來的那一條。
- **草只補新的一格**：每叢草的位置、高矮、顏色先算好，三公尺一格；走進新的一格才補，看不到的格子不送去畫。
- **遠的樹是替身**：載入時用遊戲自己的樹，從各個方位畫成一張圖集，遠處每一株只用八個頂點，日照、時辰、雨霧仍然即時算。被山擋住、不在畫面裡的樹不送去畫。
- **影子分兩張**：不會動的房舍和樹畫進一張存起來，太陽走遠或玩家走遠才重畫；會動的人和動物每張畫面只畫一小塊。
- **畫小一點再放大**：場景用較低的解析度畫，再沿著邊緣放大到整個螢幕，介面和文字不受影響。
- **穩住節奏**：畫不動時一次退一格，先降解析度，再讓草變疏；退到底還是不夠，就穩定在一半的速度，不會忽快忽慢。手機變涼了會自己調回來。
- **邊玩邊載**：下載和解碼在背景執行緒，先拿眼前的，走到哪裡載到哪裡。模型用自己的格式壓縮，貼圖依裝置給大小兩種。

**看懂測速**：設定裡按「測速」，或在網址後面加 `?bench`，大約一分鐘，隨時可以停，不會動到進度。先關掉省電模式，中途不要切到別的 App，跑完按「複製結果」。

- 第一張表是實際走一圈：平均接近 60 就是順；「最慢 1%」低於 30 會感覺到卡；紅字是常常跟不上的地點。
- 第二張表是畫一張要幾毫秒：16.7 以內跟得上 60 FPS，33.3 以內跟得上 30 FPS。
- 「場景解析度 60%」比現在快很多，表示卡在像素，遊戲會自動降解析度；幾乎沒差，表示卡在頂點或程式，請改用低一檔的畫質。

加東西的時候要注意：

- **新增一種樹**：在 `blender/trees.py` 做 `名字_trunk`（每一枝各自一塊網格）和 `名字_leaf`（一簇葉一個四邊形，貼 `leaves.py` 四格之一），跑 `env.py` 和 `bundle.py`；再到 `js/plants.js` 的 `trees()` 加一行 `mk(清單, 樹幹, 葉, {…})`，中景、替身、影子和剔除會自動產生。調 `n1`（中景留幾簇葉）、`grow`（放大）、`in`（往內收）、`dim`（直射光打幾折），讓換級時大小和亮度不變。`buildPlants()`、`tree()`、`canopy()` 和 `groundcache.js` 的樹腳範圍要各補一格。
- **畫在地上的東西**（小路、田、腳印）改 `js/groundpaint.js`、`js/groundbrush.js`，不要加在地形的材質裡：地形的材質每個像素、每張畫面都要算一次。網址加 `?gc=0` 可以退回逐像素計算的地面來比對，裝置不支援時也會自動走那條。
- **草的疏密和地面的草色**用同一套門檻，寫在 `js/grass.js` 的 `sod()` 和 `js/groundpaint.js` 的 `BASE_FS`，要改一起改，不然草會長在土上。
- **會動又有影子的東西**要在 `castMesh()` 標明，否則影子會留在原地。
- **畫之前才決定要不要顯示的東西**，要先自己呼叫一次 `updateMatrixWorld()`：隱藏的物件會跳過矩陣更新（`js/matrices.js`），沒先算好，第一次出現的那一張會畫在地圖原點。
- **新角色一建好就要設 `position`**：先載誰是照遠近排的，沒設位置會被當成在地圖中央。
- **畫模型的自訂著色器**要用 `begin_vertex` 或 `POSITION`，見 `js/geo.js` 開頭。

### 重建模型與地形

需要 Python、gcc 與 `pip install bpy numpy scipy opencv-python pycairo cairocffi scikit-image pillow numba embreex meshoptimizer`。

```bash
cd blender
python3 arch_tex.py && python3 leaves.py && python3 env.py && python3 mk.py  # 建築、植物、道具 → assets/models.js
python3 terrain.py                                                          # 真實高程 → assets/terrain.js
(cd folk  && python3 pack.py ../../assets/humans.js)                        # 十位人物
(cd fauna && python3 pack.py ../../assets/fauna.js)                         # 二十三個動物模型與大溪之靈
python3 mapcheck.py                                                         # 真實與遊戲地形對照圖
cd .. && python3 blender/bundle.py                                          # 最後一定要跑：壓成遊戲實際下載的 assets/pack/
```

- 模型是分批載入的，位置也壓成整數，自己加材質或讀頂點之前先看 `js/geo.js` 開頭的兩點說明：畫模型的自訂著色器要用 `begin_vertex` 或 `POSITION`；建場景時要讀頂點的程式用 `arrived()` 包起來。
- 遊戲只讀 `assets/pack/`，不讀上面那幾個 `assets/*.js`；重新產生任何一個之後都要再跑一次 `bundle.py`（`pip install zopfli` 會再小一點）。它最後會用 `js/worker-decode.js` 解開逐三角形比對，不符就報錯。
- 有些網站不會送出 `.bin`：改跑 `python3 blender/bundle.py --js`，內容一樣，資料檔變成 `.js`。
- 放上網站時，`assets/` 只需要 `pack/` 和 `icon/` 這兩個目錄。審閱版另外有一包 `assets/told/`（還沒有請族人看過的模型，名單在 `blender/told.txt`），公開版沒有這兩樣，也不要附。
- 人物的造型與配色在 `blender/folk/cast.py`。衣服照平裁的版型畫、用布料模擬掛上身體，再依誤差減面；模擬結果會存在 `/tmp/folk`，只改配色或臉不用重跑。`python3 build.py 名字 body,face` 可以只看一個人的樣子。
- 動物的形體、尺寸與花紋在 `blender/fauna/` 的 `mammal.py`（四足）、`bird.py`（鳥）、`herp.py`（蛙、龜、螢火蟲）、`dragon.py`（大溪之靈），第一次跑會用 gcc 編譯 `kernel.c`。只重做其中幾個：`python3 pack.py ../../assets/fauna.js jingqiang,sika`；只看一隻的樣子：`python3 build.py sika`，檢查圖在 `/tmp/fauna_m2/z_sika.jpg`。
- 每個人物與動物都有三級精細度，依距離自動切換。人物約 1.17 萬／3.9 千／1.2 千個三角形。
- 聚落要搬位置，改 `blender/terrain.py` 的 `SP`；座標換算在 `blender/geo.py`。
- `blender/human/` 是前一版以 MakeHuman 為底的人物程式，`blender/chars.*` 是前一版的物靈，現在都沒有用到，保留供參考。

## 史料與虛構

地名碑分成「史載」「傳說」「說法不一」「地形考察」四種標記。物靈、人物、對話與主線劇情是虛構的，物靈不是任何民族的信仰；地形以內政部 20 公尺高程資料為底，縮小為 1:5.56，再拿掉堤防、恢復截彎取直以前的彎曲河道。每一項的依據與可信度見 [考據筆記](docs/考據.md)。

主要依據是《臺北市文山區志》（地名、住民、大事記）、《文山區九十一年文史資料》、《清代臺灣大租調查書》、《臺灣原住民族事典》、檔案管理局的校地檔案、木柵文史工作室與文山社區大學的地方踏查、臺北市立動物園與三貓地區的動物調查。每一座碑、每一種鳥獸用了哪幾筆，遊戲的圖卷裡會列出來；完整清單在 `js/data.js` 的 `SOURCES` 與考據筆記第八節。

「番仔公館」等舊地名含有當時的歧視用語，遊戲中只為保存地名而照錄，並附說明。

## 素材授權

人物、動物、物靈與場景都由 `blender/` 的程式產生，為本專案自製。程式（包括產生模型的程式）和文字草稿有 AI 協助，依據寫在考據筆記。遊戲裡沒有畫紋面和織紋，也沒有放族語。

高程資料：內政部地政司，2016，內政部20公尺網格數值地形模型資料（[data.gov.tw/dataset/35430](https://data.gov.tw/dataset/35430)）。此開放資料依政府資料開放授權條款（Open Government Data License）進行公眾釋出，使用者於遵守本條款各項規定之前提下，得利用之。政府資料開放授權條款：<https://data.gov.tw/license>。圖磚由 [OsmHackTW/terrain-rgb](https://github.com/OsmHackTW/terrain-rgb) 轉製。核對位置用到的公車站座標來自 [OpenStreetMap](https://www.openstreetmap.org/copyright) 貢獻者（ODbL）。

程式庫是 [three.js](https://threejs.org)（MIT）。字型是霞鶩文楷 TC 與 Noto Serif TC（SIL Open Font License），從 Google Fonts 載入。前一版人物（`blender/human/`，現在沒有用到）以 MakeHuman 的基礎人體（CC0）為底。

`js/upscale.js` 的放大演算法改寫自 AMD FidelityFX Super Resolution 1.0，MIT 授權，聲明在檔案開頭。

## 目前狀態

- 主線可以從頭玩到結局。
- 還沒有在真的手機上測過效能。想幫忙測：設定裡按「測速」（或在網址後面加 `?bench`），一分鐘左右跑完，按「複製結果」貼回來。想看玩久了會不會變慢，打開「效能數據」（`?perf`）玩 15 分鐘，再按「複製數據」。
- 史料還沒有經過專家審訂；和原住民族有關的內容，還沒有請族人看過。
