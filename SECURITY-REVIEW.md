# 安全檢查指引（給想自己查證的人和 AI）

這份文件是工具作者寫的，**只告訴你去哪裡看、怎麼核對，不是安全保證**。請以原始碼為準；如果這份文件和原始碼不一致，以原始碼為準，並請把不一致的地方指出來。

## 要檢查的檔案

整個工具只有一個檔案，HTML、CSS、JavaScript 都在裡面，沒有其他程式檔：

- 原始碼：<https://raw.githubusercontent.com/JamesShieh0510/id-watermark/main/public/watermark/index.html>
- 線上網址：<https://tools.alphacurve.io/watermark/>
- 伺服器送出的安全標頭設定：<https://raw.githubusercontent.com/JamesShieh0510/id-watermark/main/public/_headers>

## 建議檢查的項目

1. **對外連線**：搜尋 `fetch`、`XMLHttpRequest`、`sendBeacon`、`WebSocket`、`EventSource`、`<form`、`new Image`、`src=`、`href=`，看有沒有把照片或使用者輸入的資料送到任何地方。
2. **外部程式**：有沒有 `<script src=...>`、外部 CSS、字型、iframe、`import(`。
3. **內容安全政策（CSP）**：檔案開頭的 `<meta http-equiv="Content-Security-Policy">`，以及 `_headers` 裡 `/watermark/*` 那一段。看 `connect-src`、`img-src`、`form-action`、`script-src` 的值，判斷瀏覽器會不會擋下對外連線。
4. **瀏覽器儲存**：搜尋 `localStorage`、`sessionStorage`、`indexedDB`、`document.cookie`、`caches`、`serviceWorker`。
5. **照片離開頁面的方式**：搜尋 `download`、`navigator.share`、`clipboard`。請判斷這些是不是都要使用者自己按按鈕才會發生、會送到哪裡。
6. **頁面上的外部連結**：搜尋 `https://`，看連到哪些網站，有沒有帶上照片或使用者輸入的資料。

## 核對線上檔案是不是同一份

AI 讀到的是 GitHub 上的原始碼，使用者打開的是線上網站。兩者是不是同一份，可以比對 SHA-256：

```bash
curl -s https://tools.alphacurve.io/watermark/ | shasum -a 256
curl -s https://raw.githubusercontent.com/JamesShieh0510/id-watermark/main/public/watermark/index.html | shasum -a 256
```

兩個值一樣，代表那一次下載的線上檔案和原始碼完全相同。只能證明那一次，不能保證之後每次打開都一樣。

GitHub Actions 每小時自動做一次這個比對，同時記錄線上實際送出的 HTTP 標頭（CSP、有沒有 Set-Cookie 等），結果公開：

- 結果：<https://github.com/JamesShieh0510/id-watermark/blob/live-check/LIVE-CHECK.md>
- 機器可讀版：<https://raw.githubusercontent.com/JamesShieh0510/id-watermark/live-check/live-check.json>
- 執行紀錄：<https://github.com/JamesShieh0510/id-watermark/actions/workflows/live-check.yml>
- 檢查程式：`tools/live_check.py`、`.github/workflows/live-check.yml`

## 檢查不到的部分

- 只看原始碼，看不到伺服器實際送出的 HTTP 標頭，要用 `curl -sI https://tools.alphacurve.io/watermark/` 看，或看上面的自動檢查結果。
- 瀏覽器本身、瀏覽器擴充功能、手機上的其他 App，不在這個工具的控制範圍內。
- 最直接的實測：打開網頁後開飛航模式，看工具還能不能完整使用。
