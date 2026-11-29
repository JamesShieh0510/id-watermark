# 證件照浮水印（id-watermark）

免費的證件照浮水印工具。**照片全程在你的瀏覽器裡處理，這個網頁沒有上傳功能。**

1. 選照片 → 2. 打上「僅供○○申請使用＋日期」斜向滿版浮水印 → 3. 用全黑色塊遮住用不到的欄位 → 4. 下載 JPG／PNG（或直接分享到 LINE）

![手機畫面](docs/mobile-390x844.png)

## 為什麼可以相信它沒上傳

| 疑慮 | 怎麼回答 |
|---|---|
| 照片會不會傳到伺服器？ | 沒有伺服器程式。照片用 Canvas 在瀏覽器裡畫，程式裡沒有任何上傳、`fetch`、`XMLHttpRequest`。 |
| 程式說沒有，但會不會偷偷加？ | 內容安全政策（CSP）寫死 `connect-src 'none'`、`img-src blob: data:`、`form-action 'none'`：瀏覽器會拒絕這個網頁的所有對外連線，不是「承諾不傳」而是「傳不出去」。同時放在 HTTP 標頭（`public/_headers`）和 `<meta>`。 |
| 第三方程式、字型、分析？ | 沒有。`default-src 'none'`，唯一的程式和樣式用 SHA-256 hash 白名單鎖住，改一個字就不會執行；字型用系統字。沒有 cookie、localStorage、分析、廣告。 |
| 怎麼自己驗證？ | 打開網頁後開飛航模式照樣能用；或下載這個 HTML 檔斷網直接開；或用電腦 DevTools 的 Network 分頁看。 |
| GPS／拍攝資訊？ | 照片重新繪製到 Canvas 再輸出，EXIF（含 GPS、手機型號、時間）全部不會帶出去。測試有驗證。 |
| 浮水印會不會被裁掉？ | 半透明、斜 30 度、交錯鋪滿整張，不是角落一小塊。 |
| 遮罩會不會被還原？ | 用不透明的純黑矩形直接畫進像素，不是模糊。 |
| 用完照片還在嗎？ | 不存任何地方。「清除照片」會清空畫布、釋放 blob URL。 |
| 被嵌進別人網站騙人？ | `frame-ancestors 'none'`、`X-Frame-Options: DENY`。 |

## 專案結構

```
public/            ← 要部署的只有這個資料夾
  index.html       ← 整個工具（HTML + CSS + JS 都在這一個檔，約 30 KB）
  _headers         ← Cloudflare Pages／Netlify 的安全標頭（CSP 等）
tools/
  update_csp.py    ← 改了 index.html 的程式或樣式後，重新計算 CSP hash
  serve.py         ← 本機預覽（會套用 _headers，跟線上一致）
tests/
  make_fake_id.py  ← 產生假身分證（王小明／A1XXXXXXXX／範例，含假 GPS）
  e2e.py           ← Playwright 端到端測試
docs/              ← 截圖與輸出範例
```

沒有框架、沒有 npm、沒有打包步驟。唯一的「步驟」是改程式後跑 `python3 tools/update_csp.py`，因為 CSP 用 hash 鎖住內嵌程式（這樣單一 HTML 檔下載後離線開也能用，又不用開 `'unsafe-inline'`）。

## 本機開發與測試

```bash
python3 tools/serve.py 8787          # http://127.0.0.1:8787/
python3 tools/update_csp.py          # 改過 index.html 後
python3 tools/update_csp.py --check  # 檢查 hash 是否最新

# 測試需要 playwright 和 Pillow
~/video-work/.venv/bin/python tests/e2e.py
```

測試內容：手機 390×844 開頁 → 立刻切離線 → 上傳假證件 → 沒填用途會被擋 → 填用途 → 滑鼠和觸控各畫一個遮罩 → 下載 → 檢查輸出無 EXIF／GPS、遮罩區全黑、浮水印鋪滿四個象限 → 確認處理過程零網路請求 → 架一個假的「收資料伺服器」，在頁面裡試 `fetch`、`sendBeacon`、外連圖片，確認它收到 0 個請求 → `file://` 離線開單檔再跑一次。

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
- 照片長邊超過 2400 px 會先縮小（省手機記憶體，證件照用不到更大）。
- `require-trusted-types-for` 目前只有 Chromium 系瀏覽器會執行；其他瀏覽器忽略，但 `connect-src 'none'` 等核心規則各瀏覽器都支援。
- 「清除」只能清掉網頁持有的資料；手機相簿裡的原圖和下載的成品要自己刪。
- 網站主機（Cloudflare）跟所有網站一樣，會有開網頁時的基本連線紀錄（IP、時間），但碰不到照片。頁面上的隱私說明有寫。

## 授權

MIT，見 [LICENSE](LICENSE)。作者：[@ai.jamessh](https://www.instagram.com/ai.jamessh/)
