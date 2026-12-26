# 線上檔案自動檢查結果

- 檢查時間（UTC）：2026-12-26T16:30:42Z
- 結果：✅ 全部一致
- 比對的原始碼版本：[6a41793](https://github.com/JamesShieh0510/id-watermark/commit/6a417939edc207cfd1b3489694a7b93f47dccb87)
- 這次執行的紀錄：https://github.com/JamesShieh0510/id-watermark/actions/runs/51975644682

這份結果由 GitHub Actions 每小時自動產生（程式：`tools/live_check.py`、`.github/workflows/live-check.yml`），做法是從 GitHub 的機器下載線上網頁，計算 SHA-256，跟 repo 裡同一個檔案比對，並記錄伺服器實際送出的 HTTP 標頭。
它只能證明「檢查當下」線上檔案和原始碼一樣，不能保證之後每次打開都一樣。

## https://tools.alphacurve.io/

- 原始碼：`public/index.html`
- 原始碼 SHA-256：`8ced1988fd89ae33150210b25f28b2e236af61eb28943b01f58e9bd90c331fd0`
- 線上 SHA-256：`8ced1988fd89ae33150210b25f28b2e236af61eb28943b01f58e9bd90c331fd0`
- 一樣嗎：✅ 一樣
- 問題：沒有

線上實際送出的安全標頭：

```
content-security-policy: default-src 'none'; style-src 'sha256-hTUeB9BBBksTM5lpROcePxQQEBCI16bEjc/9Kane46s='; img-src 'self' data:; connect-src 'none'; font-src 'none'; media-src 'none'; object-src 'none'; frame-src 'none'; worker-src 'none'; manifest-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'
strict-transport-security: max-age=31536000
x-content-type-options: nosniff
x-frame-options: DENY
referrer-policy: no-referrer
cross-origin-opener-policy: same-origin
cross-origin-resource-policy: same-origin
permissions-policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=(), hid=(), interest-cohort=(), browsing-topics=()
cache-control: no-cache, no-transform
```

## https://tools.alphacurve.io/watermark/

- 原始碼：`public/watermark/index.html`
- 原始碼 SHA-256：`2047a65ebbe629531311ebdd1ac0103906af9a2e1a11781f8ac035083451b471`
- 線上 SHA-256：`2047a65ebbe629531311ebdd1ac0103906af9a2e1a11781f8ac035083451b471`
- 一樣嗎：✅ 一樣
- 問題：沒有

線上實際送出的安全標頭：

```
content-security-policy: default-src 'none'; script-src 'sha256-C+QLFYSuVsq+SthWzZd9bUjW3peYLccn2u0m6moKFAA='; style-src 'sha256-7Lle9/6egt7fwrkU7iZUEGII4bp9MFvFRJaSs+Q4EyY='; img-src 'self' blob: data:; connect-src 'none'; font-src 'none'; media-src 'none'; object-src 'none'; frame-src 'none'; worker-src 'none'; manifest-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'; trusted-types 'none'
strict-transport-security: max-age=31536000
x-content-type-options: nosniff
x-frame-options: DENY
referrer-policy: no-referrer
cross-origin-opener-policy: same-origin
cross-origin-resource-policy: same-origin
permissions-policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=(), hid=(), interest-cohort=(), browsing-topics=()
cache-control: no-cache, no-transform
```

## https://tools.alphacurve.io/hacker-game/

- 原始碼：`public/hacker-game/index.html`
- 原始碼 SHA-256：`94ac3bbb2ffdaa386c637a26c76a83370151ff687d7e5208acda5fcf2ef518d4`
- 線上 SHA-256：`94ac3bbb2ffdaa386c637a26c76a83370151ff687d7e5208acda5fcf2ef518d4`
- 一樣嗎：✅ 一樣
- 問題：沒有

線上實際送出的安全標頭：

```
content-security-policy: default-src 'none'; script-src 'sha256-I9VMHv9urT321RNVgpDzh9qIkmJhP87wpU/geMp3QNE='; style-src 'sha256-2/o+ACb544smU4YC8UCG5TH2LuOOraZVJHFKc4afiBo='; img-src 'self' blob: data:; connect-src 'none'; font-src 'none'; media-src 'self'; object-src 'none'; frame-src 'none'; worker-src 'none'; manifest-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'; trusted-types 'none'
strict-transport-security: max-age=31536000
x-content-type-options: nosniff
x-frame-options: DENY
referrer-policy: no-referrer
cross-origin-opener-policy: same-origin
cross-origin-resource-policy: same-origin
permissions-policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=(), hid=(), interest-cohort=(), browsing-topics=()
cache-control: no-cache, no-transform
```

## https://tools.alphacurve.io/reports/anthropic-agents/

- 原始碼：`public/reports/anthropic-agents/index.html`
- 原始碼 SHA-256：`1d0e3bf402c33daf412fd37f7ec3c34600d2d5a13b9acbfc79dad5b82368700d`
- 線上 SHA-256：`1d0e3bf402c33daf412fd37f7ec3c34600d2d5a13b9acbfc79dad5b82368700d`
- 一樣嗎：✅ 一樣
- 問題：沒有

線上實際送出的安全標頭：

```
content-security-policy: default-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; connect-src 'none'; object-src 'none'; frame-src 'none'; worker-src 'none'; manifest-src 'none'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'
strict-transport-security: max-age=31536000
x-content-type-options: nosniff
x-frame-options: DENY
referrer-policy: no-referrer
cross-origin-opener-policy: same-origin
cross-origin-resource-policy: same-origin
permissions-policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=(), hid=(), interest-cohort=(), browsing-topics=()
cache-control: no-cache, no-transform
x-robots-tag: noindex, nofollow
```
