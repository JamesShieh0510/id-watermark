# 證件照浮水印（id-watermark）

**線上使用：<https://tools.alphacurve.io/watermark/>**（照片全程在你的瀏覽器裡處理，不會上傳）

其他工具：<https://tools.alphacurve.io>

免費的證件照浮水印工具。**照片全程在你的瀏覽器裡處理，這個網頁沒有上傳功能。**

1. 選照片 → 2. 打上「僅供○○申請使用＋日期＋追蹤碼」斜向滿版浮水印 → 3. 用全黑色塊遮住用不到的欄位 → 4. 下載 JPG／PNG（或直接分享到 LINE）

| 首頁 | 完成畫面（安全檢查） | 驗證結果 |
|---|---|---|
| ![首頁](docs/v3-home.png) | ![完成畫面](docs/v3-finish.png) | ![驗證](docs/v3-verify.png) |

輸出範例（追蹤碼＋防翻拍細紋＋簽章 QR）：

![輸出範例](docs/result-signed-sample.jpg)

## 功能

| 功能 | 預設 | 在哪裡 |
|---|---|---|
| 浮水印「僅供○○申請使用 日期 #追蹤碼」 | 開 | 步驟 2 |
| **外流追蹤碼**（例如 `#K7Q2`） | 開 | 步驟 2「進階」可關 |
| 防翻拍細紋（很淡的交錯波浪線） | 開 | 步驟 2「進階」可關 |
| 數位簽章 QR code | 關 | 步驟 2「進階」 |
| 安全檢查清單：GPS 已去除／浮水印／已遮 N 處／追蹤碼／簽章 | — | 步驟 4 |
| 點照片放大檢視（兩指縮放、點兩下放大；第 3 步除外） | — | 步驟 1、2、4 |
| 下載發送紀錄（.txt） | — | 步驟 4「進階：記錄這張照片傳給誰」（預設收起） |
| 驗證一張照片 | — | 「為什麼可以放心？」第 5 點 |
| 下載整個工具（單一 HTML，只有電腦） | — | 「為什麼可以放心？」裡面 |
| 安裝成 App（手機有一步一步的教學圖層）、分享給朋友 | — | 步驟 5「覺得好用？」（和「清除照片」同一步） |
| 上方步驟列可以點，直接跳到任一步（沒選照片只能在第 1 步；沒填用途跳 3、4 步會回到第 2 步提示） | — | 頁面上方 |

### 外流追蹤碼

- 每張輸出都有一組 4 碼隨機碼，用 `crypto.getRandomValues` 產生，字母表 `23456789ABCDEFGHJKLMNPQRSTUVWXYZ`（去掉 0/O、1/I 這類容易看錯的字），共 32⁴ ≈ 100 萬種。
- 追蹤碼接在浮水印文字後面，也放進下載檔名。
- 換一張照片，或回去改了用途／日期，就會換一組新碼：同一張證件給房東和給銀行，拿到的碼不同。
- **「下載發送紀錄」** 在本機產生一個 `.txt`：追蹤碼、用途、日期、傳給誰（可不填）、浮水印全文、照片檔名、照片的 SHA-256、簽章指紋、建立時間。這是 Blob 直接下載，網頁不存任何東西。
- SHA-256 只能證明「某個檔案就是當初傳出去的那一份」；對方重新壓縮或截圖後雜湊就會不同，這時候要靠浮水印上的追蹤碼。

### 數位簽章 QR code（進階，預設關）

- 用 WebCrypto **Ed25519** 簽名；瀏覽器不支援時自動改用 **ECDSA P-256**，介面會寫出來。
- 被簽的內容：`IDWM1 <演算法>`、用途、日期、追蹤碼、公鑰指紋（公鑰 SHA-256 前 8 bytes）。QR 裡放這 5 行＋簽章＋公鑰（base64url），一般 QR 掃描器讀得出純文字。
- 金鑰：預設每張照片產生新的一把。想一直用同一把，按「下載金鑰檔」（JWK，含私鑰），下次「載入金鑰檔」。**不存在 localStorage 或任何瀏覽器儲存空間**，按「清除照片」也會一起丟掉。
- 驗證：「為什麼可以放心？」第 5 點的「驗證一張照片」→ 選圖 → 在本機解 QR、驗簽，顯示「內容沒被改過 ✓」或「驗證失敗 ✗」、公鑰指紋；載入自己的金鑰檔會顯示指紋是否相同。
- **限制（誠實說明）**：簽章只證明「QR 裡的文字沒被改過、是同一把金鑰簽的」，**不能證明金鑰是誰的**。任何人都能自己產生一把金鑰簽一張圖；要確認是你，對方得事先知道你的公鑰指紋。簽章也不保護 QR 以外的畫面：有人把 QR 剪下貼到別張圖，驗證一樣會過，所以它是補充，不取代浮水印。
- QR 大小：模組 = 照片短邊 / 250（最少 3 px），1600×1010 的照片約 250 px 見方，放右下角白底。測試確認 JPEG 品質 70 重壓＋縮到 60% 後仍能驗證；翻拍（有透視變形）讀不到。

### QR code 實作與授權

沒有用任何第三方程式庫，QR 編碼、解碼、Reed-Solomon 糾錯都寫在 `index.html` 裡（`// QR-BEGIN` 到 `// QR-END`，約 400 行）：

- 編碼器的版本表、分塊、遮罩與格式資訊的寫法，參考 [Project Nayuki 的 QR Code generator library](https://www.nayuki.io/page/qr-code-generator-library)（MIT License，Copyright © Project Nayuki），重新改寫成只支援位元組模式＋M 級糾錯的精簡版。原授權：
  > Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.
- 解碼器（找定位框、仿射取樣、格式資訊、Berlekamp-Massey／Forney 糾錯）是自己寫的，只處理沒有透視變形的 QR。

## 下載整個工具，離線自己用

**用電腦**打開網頁，展開「🔒 為什麼可以放心？」，裡面有「下載整個工具（電腦版）」按鈕。手機沒辦法直接打開下載的網頁檔，所以手機上那裡改成顯示「只有電腦能用」的說明。整個工具就是 `index.html` 一個檔案：下載後用瀏覽器直接打開（`file://`），不需要網路、不需要這個網站，追蹤碼、簽章、驗證都能用（測試有把檔案複製到別的資料夾、離線跑完整流程）。

原始碼：<https://github.com/JamesShieh0510/id-watermark>

## 核對線上檔案（不用信任伺服器）

這個工具沒有 Service Worker，每次打開網站都是用 Cloudflare 當下給的檔案。想確認線上版本跟這裡的原始碼一模一樣，可以比對 SHA-256：

- 目前 `public/watermark/index.html` 的 SHA-256：<!-- index-sha256 -->`2047a65ebbe629531311ebdd1ac0103906af9a2e1a11781f8ac035083451b471`<!-- /index-sha256 -->
- 自己算線上版本：`curl -s https://tools.alphacurve.io/watermark/ | shasum -a 256`
- 或跟 GitHub 上的檔案比：`curl -s https://raw.githubusercontent.com/JamesShieh0510/id-watermark/main/public/watermark/index.html | shasum -a 256`

GitHub Actions 每小時自動做一次這個比對，並記錄線上實際的安全標頭，結果在 [`live-check` 分支的 LIVE-CHECK.md](https://github.com/JamesShieh0510/id-watermark/blob/live-check/LIVE-CHECK.md)（機器可讀版：`live-check.json`）。比對不一致時，那次排程會失敗。

三個值要一樣。更保險的做法是用「下載整個工具」存一份到電腦，之後都用那份。這個 hash 由 `tools/update_csp.py` 在每次改 `index.html` 時自動更新。

## 安裝成 App（PWA）

- **Android Chrome／電腦 Chrome、Edge**：步驟 5「覺得好用？」裡的「安裝成 App」，會跳出瀏覽器的安裝視窗（`beforeinstallprompt`）。
- **手機沒有安裝視窗時**（iPhone、iPad、Samsung 瀏覽器、其他 Android 瀏覽器），按「安裝成 App」會開一個半透明的**教學圖層**：一次一步，可以「上一步／下一步」、按 Esc 或點外面關掉。

  **不用箭頭指位置。** 同一個瀏覽器的按鈕位置也會變：例如 iOS Chrome 在小螢幕（mini／SE）是上方網址列右邊的分享鍵，在 iPhone 16 Pro 則是下方左邊的選單；使用者也可以自己把網址列移到上面或下面。網頁偵測不到這些，所以教學只教「認圖示」：第一步把可能的圖示都畫出來（iPhone：分享 □↑、⋯ 或 ≡；Android：⋮ 或 ≡），並說明「上方或下方都有可能」。測試會檢查步驟文字裡沒有「右上／右下」這類固定位置。

  | 裝置／瀏覽器 | 步驟 |
  |---|---|
  | iPhone／iPad（Safari、Chrome、Edge…） | 找「分享 □↑」、「⋯」或「≡」→ 分享選單示意圖：先點「⌄ 顯示更多」，再往下滑點「加入主畫面」→ 按「加入」；中英文介面名稱並列（View More、Add to Home Screen）（Safari 26 以後先確認「以網頁 App 打開」） |
  | Android Chrome（沒跳安裝視窗時） | 找「⋮」或「≡」選單 → 安裝應用程式／加到主畫面 → 安裝 |
  | Samsung 瀏覽器 | 找「⋮」或「≡」選單 → 新增頁面至 → 主畫面 → 新增 |
  | LINE／IG／FB 等 App 內建瀏覽器 | 先說明要換到手機瀏覽器；LINE 直接給「用 Safari／Chrome 開啟」按鈕（網址加 `openExternalBrowser=1`），其他 App 給「複製網址」按鈕，並教找「⋯」或「⋮」→「用瀏覽器開啟」 |

  卡片下方有「找不到？看各瀏覽器的做法」折疊區，逐一列出各瀏覽器的做法，並附「複製網址」。
- **電腦**沒有安裝視窗時（Safari、Firefox）：顯示文字說明（Mac Safari：「檔案」→「加入 Dock」）。
- 已經用 App 開啟時（`display-mode: standalone`）按鈕會隱藏。
- 「分享給朋友」用 Web Share API **只分享網址**，絕不分享照片；不支援的瀏覽器改成複製網址。
- `public/watermark/manifest.webmanifest`＋`public/watermark/icons/`（192、512、maskable 512、apple-touch-icon 180，由 `tools/make_icons.py` 產生）。

| iPhone 第 1 步 | 「找不到？」展開 | 在 LINE 裡打開 | Android Chrome |
|---|---|---|---|
| ![](docs/v5-ios26-step1.png) | ![](docs/v5-help.png) | ![](docs/v5-line.png) | ![](docs/v5-android-chrome-step1.png) |

**為什麼沒有 Service Worker**：Chrome 現在只要 manifest 就判定可安裝（測試用 CDP `Page.getInstallabilityErrors` 確認是 0 個錯誤）。加 SW 才能「沒網路時從主畫面打開」，但它要開 `worker-src`，而且 SW 能攔截所有請求，等於多一段要審的程式、多一個可能出錯的地方。這個工具已經有「下載單一 HTML 離線用」，所以選擇不加，CSP 維持 `worker-src 'none'`、`connect-src 'none'`。代價：從主畫面打開 App 時需要網路載入頁面（載入後照樣可以斷網使用）。

## 為什麼可以相信它沒上傳

| 疑慮 | 怎麼回答 |
|---|---|
| 照片會不會傳到伺服器？ | 沒有伺服器程式。照片用 Canvas 在瀏覽器裡畫，程式裡沒有任何上傳、`fetch`、`XMLHttpRequest`。 |
| 程式說沒有，但會不會偷偷加？ | 內容安全政策（CSP）寫死 `connect-src 'none'`、`img-src 'self' blob: data:`（`'self'` 只為了 App 圖示：Chrome 讀 App 圖示也受這條規則管）、`form-action 'none'`：網頁程式主動發出的連線（fetch、圖片、表單、WebSocket 等）都會被瀏覽器擋下，不是「承諾不傳」而是「程式傳不出去」。例外是使用者自己按的連結和分享。同時放在 HTTP 標頭（`public/_headers`）和 `<meta>`。 |
| 簽章金鑰、發送紀錄存在哪？ | 不存。金鑰只在記憶體，要留就自己下載金鑰檔；發送紀錄是直接下載的 .txt。測試確認 localStorage／sessionStorage／IndexedDB 都是空的。 |
| 第三方程式、字型、分析？ | 沒有。`default-src 'none'`，唯一的程式和樣式用 SHA-256 hash 白名單鎖住，改一個字就不會執行；字型用系統字。沒有 cookie、localStorage、分析、廣告。 |
| 怎麼自己驗證？ | 打開網頁後開飛航模式照樣能用；或下載這個 HTML 檔斷網直接開；或用電腦 DevTools 的 Network 分頁看。 |
| GPS／拍攝資訊？ | 照片重新繪製到 Canvas 再輸出，EXIF（含 GPS、手機型號、時間）全部不會帶出去。測試有驗證。 |
| 浮水印會不會被裁掉？ | 半透明、斜 30 度、交錯鋪滿整張，不是角落一小塊。 |
| 遮罩會不會被還原？ | 用不透明的純黑矩形直接畫進像素，不是模糊。 |
| 用完照片還在嗎？ | 不存任何地方。「清除照片」會清空畫布、釋放 blob URL。 |
| 被嵌進別人網站騙人？ | `frame-ancestors 'none'`、`X-Frame-Options: DENY`。 |

## 專案結構

```
public/            ← 要部署的只有這個資料夾（線上是 tools.alphacurve.io）
  index.html       ← 工具目錄首頁（純 HTML＋CSS，沒有 JavaScript）
  404.html         ← 找不到頁面
  _headers         ← Cloudflare Pages／Netlify 的安全標頭；每個頁面有自己的 CSP 規則
  watermark/       ← 證件照浮水印（tools.alphacurve.io/watermark/）
    index.html     ← 整個工具（HTML + CSS + JS + QR 編解碼都在這一個檔，約 105 KB）
    manifest.webmanifest, icons/  ← 安裝成 App 用（離線單檔不需要）
  hacker-game/     ← 防駭互動遊戲（tools.alphacurve.io/hacker-game/）
    index.html     ← 整個遊戲；關卡資料由 tools/build_game.py 嵌入，不要直接改 <script id="levels">
    og.png, icon-192.png  ← 由 tools/make_game_images.py 從遊戲場景產生
  reports/         ← IG 贈品報告（不列在首頁／sitemap，noindex；只給拿到連結的人）
    anthropic-agents/  ← 「AI 代理也會開會開不完？」index.html＋report.pdf
                          原始檔在 ~/video-work/reports/anthropic-agents/（src.html → build.py），這裡只放輸出，不要直接改
game/
  levels.json      ← 遊戲關卡、章節、勳章分級（改這個檔）
tools/
  build_game.py    ← 檢查 levels.json、嵌進遊戲頁面、更新 CSP hash
  update_csp.py    ← 改了頁面的程式或樣式後，重新計算每個頁面的 CSP hash
  serve.py         ← 本機預覽（會套用 _headers，跟線上一致）
  make_icons.py    ← 產生 App 圖示
tests/
  make_fake_id.py  ← 產生假身分證（王小明／A1XXXXXXXX／範例，含假 GPS）
  e2e.py           ← Playwright 端到端測試（浮水印、首頁）
  game.py          ← Playwright 遊戲測試（每一關的每個選項都走過）
docs/              ← 截圖與輸出範例
```

### 同一個網域放多個工具

`tools.alphacurve.io` 底下的工具共用同一個網域，瀏覽器會讓它們共用儲存空間和權限。所以這裡的規則是：

- 每個工具在 `_headers` 有自己的 CSP 規則（`/watermark/*`），首頁用 `/`。**CSP 不要寫在 `/*`**：Cloudflare 會把符合的多條規則合併，CSP 就會變成兩條都要遵守。
- 證件照浮水印不使用瀏覽器儲存空間（測試會檢查），所以不會留下東西給同網域的其他頁面讀。
- 唯一的例外是防駭遊戲：它用 `localStorage` 存闖關進度，裡面沒有個資，被同網域的頁面讀到也沒關係。
- 之後加的工具如果要連網路、用第三方程式庫或存資料，就不要放在這個網域，改開獨立子網域。

沒有框架、沒有 npm、沒有打包步驟。唯一的「步驟」是改程式後跑 `python3 tools/update_csp.py`，因為 CSP 用 hash 鎖住內嵌程式（這樣單一 HTML 檔下載後離線開也能用，又不用開 `'unsafe-inline'`）。

## 本機開發與測試

```bash
python3 tools/serve.py 8787          # http://127.0.0.1:8787/
python3 tools/update_csp.py          # 改過 index.html 後
python3 tools/update_csp.py --check  # 檢查 hash 是否最新

# 測試需要 playwright 和 Pillow
~/video-work/.venv/bin/python tests/e2e.py
```

測試內容（140 項）：手機 390×844 開頁 → 立刻切離線 → 上傳假證件 → 沒填用途會被擋 → 填用途 → 滑鼠和觸控各畫一個遮罩 → 下載照片＋發送紀錄 → 檢查輸出無 EXIF／GPS、遮罩區全黑、浮水印鋪滿四個象限、追蹤碼出現在浮水印和紀錄檔、紀錄檔的 SHA-256 等於照片 → 開簽章再跑一次 → zbar 讀得出 QR → JPEG 品質 70＋縮 60% 後驗證通過、竄改用途後驗證失敗、載入金鑰檔比對指紋 → 瀏覽器儲存空間是空的 → 確認全程零網路請求 → 架一個假的「收資料伺服器」，在頁面裡試 `fetch`、`sendBeacon`、外連圖片，確認它收到 0 個請求 → PWA：manifest、圖示尺寸、Chrome 可安裝性、分享只送網址、複製網址備援、iOS 說明 → 模擬不支援 Ed25519 的瀏覽器（改用 P-256）→ 把單一 HTML 複製到別的資料夾，`file://` 離線再跑一次（含簽章與驗證）。

`zbarimg`（`brew install zbar`）沒裝的話會跳過那一項。

## 防駭互動遊戲

關卡全部在 `game/levels.json`，改完跑 `python3 tools/build_game.py`，再跑 `~/video-work/.venv/bin/python tests/game.py`。

- **順序**：`rank` 1–10 是「十大攻擊手法」，照數字排；`rank: null` 的接在後面，依 `chapter`（`more`、`vibe`）排。整個遊戲連續闖關，章節只是畫面上的標籤。只換排名就只改 `rank`。
- **每關**：角色（`who`）、時間地點（`when`）、對話（`talk`）、舞台（`stage`）、畫面元件（`blocks`）、答對後角色的回應（`thanks`）、原理和防法。`fact` 是附來源的小知識（選填）；`sources` 是查證紀錄，留在 repo，不會放進頁面。
- **互動（`mode`）**：`choice` 二選一或三選一（加 `seconds`、`timeout` 就是限時）、`spot` 在畫面上點出可疑處、`order` 照順序點。
- **失敗結果（`outcome.type`）**：steal 睡夢中被轉錢、takeover 帳號被接管、remote 手機被遙控、leak 檔案被搬走、robot AI 幫忙搬、bill 帳單暴增、nosignal 門號被搶、public 資料被公開。
- **計分**：第一次就答對 100 分，錯一次 40 分，錯兩次 10 分。連續第一次就答對，從第二關起每關多 20 分。
- **勳章**：只看基本分占已過關卡滿分的比例，不含連擊，所以中途也能算。90% 以上資安專家、70% 以上駭客剋星、40% 以上防駭客小幫手、其他資安新芽。
- **來源不足的關卡**（mfa-bomb、sim-swap、fake-package 等）：不放數據，`sources` 標「一般原理，無近期統計」。
- **語音**：台詞在 `game/voice-script.json`，音檔在 `public/hacker-game/voice/A`、`B`（AI 合成）。跟著音效開關，預設關。每個角色開局時抽 A 或 B，整局固定，跟進度一起存。畫面上的字改了，建置時會擋下並列出要重配的檔案。CSP 為此開放 `media-src 'self'`，`connect-src` 仍是 `'none'`。
- **內容限制**：建置時會擋下疑似網址、網域、IP、指令和執行檔名稱。畫面一律標「示意」。
- 不收集輸入、不連網。
- **存檔**：進度自動存在 `localStorage` 的 `hacker-game`（只有關卡 id、錯幾次、這關選過的選項）。「複製連結，換裝置繼續玩」把進度放在網址的 `#p=` 後面，瀏覽器不會把它送到伺服器；「分享給朋友」用的是不帶進度的網址。

## 部署（Cloudflare Pages，免費）

**不需要買網域**，免費的 `xxx.pages.dev` 就能用。

### 方法 A：拖拉上傳（不用裝任何東西）
1. 登入 Cloudflare（免費帳號）→ 左側 **Workers & Pages** → **Create** → 選 **Pages** → **Upload assets**（直接上傳）。
2. 專案名稱填 `id-watermark`（網址會是 `https://id-watermark.pages.dev`，名稱被用走就換一個）。
3. 把 **`public` 資料夾**拖進去 → **Deploy**。
4. 部署完打開網址，用電腦 DevTools → Network → 點文件，看 Response Headers 有沒有 `content-security-policy`。

### 方法 B：一行指令
```bash
npx wrangler login                                    # 第一次才需要
npx wrangler pages deploy public --project-name id-watermark
```

### 免費 vs 會花錢
| 項目 | 費用 |
|---|---|
| Pages 靜態網站、`*.pages.dev` 網址、HTTPS | 免費 |

> 綁自訂網域時，`_headers` 已加 `Cache-Control: no-transform`，避免 Cloudflare 在網域層級開的功能（Bot Fight Mode JS 偵測、Web Analytics、Email Obfuscation 等）改寫或注入 HTML。
| 靜態檔案流量、請求數 | 免費方案不限 |
| 部署次數 | 免費方案每月 500 次，夠用 |
| 自訂網域（例如 `xxx.com`） | 要另外買網域，約每年 US$10 上下；**不需要** |
| Pages Functions／Workers（後端） | 這個工具**不要**開，開了就不是純前端 |
| Web Analytics、Zaraz | 免費但**不要開**：會注入追蹤程式（也會被 CSP 擋），跟「不收集」矛盾 |

如果以後接自訂網域：在該網域的 Cloudflare 設定裡關掉 Rocket Loader、Email Obfuscation、自動注入的 Web Analytics，它們會改寫 HTML、跟 CSP hash 衝突。

### 平台比較（2026/11 查詢）
| | Cloudflare Pages | GitHub Pages | Netlify |
|---|---|---|---|
| 費用 | 免費 | 免費（公開 repo） | 免費方案改成點數制：每月 300 credits，流量 20 credits/GB（≈15 GB/月），用完要等下個月或升級 |
| 流量 | 免費方案不限 | 軟上限 100 GB/月 | 約 15 GB/月 |
| 自訂 HTTP 標頭（CSP） | ✅ `_headers` | ❌ 只能用 `<meta>`，`frame-ancestors` 無效 | ✅ `_headers` |
| 結論 | **推薦** | 可當備援（要公開 repo） | 爆紅時可能被暫停 |

## 已知取捨

- **沒有 Service Worker**：選擇「單一 HTML 檔」來達成離線。打開網頁後斷網整個流程都能用；也可以下載這個檔離線開。代價是「沒網路時重新整理網頁」要靠瀏覽器快取，不保證能開。這樣換到的是 CSP 完全不用為 Service Worker 開 `connect-src` 例外。
- 追蹤碼是 4 碼（約 100 萬種），夠用來分辨自己傳出去的幾十份；同一張照片、同一個用途和日期重複下載會是同一組碼，要分給兩個人請改一下用途。
- 簽章 QR 約佔照片短邊的 1/4。再小的話縮圖後就讀不到，這是「小」和「縮圖重壓後還能驗證」之間的取捨。驗證只認得這個工具產生、沒被翻拍的 QR。
- Ed25519 需要較新的瀏覽器（Chrome 137+、Safari 17+、Firefox 129+）；舊瀏覽器自動改用 P-256。用 Ed25519 簽的圖，在不支援的瀏覽器上會顯示「無法驗證」。
- 照片長邊超過 2400 px 會先縮小（省手機記憶體，證件照用不到更大）。
- `require-trusted-types-for` 目前只有 Chromium 系瀏覽器會執行；其他瀏覽器忽略，但 `connect-src 'none'` 等核心規則各瀏覽器都支援。
- 「清除」只能清掉網頁持有的資料；手機相簿裡的原圖和下載的成品要自己刪。
- 網站主機（Cloudflare）跟所有網站一樣，會有開網頁時的基本連線紀錄（IP、時間），但碰不到照片。頁面上的隱私說明有寫。

## 授權

MIT，見 [LICENSE](LICENSE)。作者：[@ai.jamessh](https://www.instagram.com/ai.jamessh/)
