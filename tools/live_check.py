#!/usr/bin/env python3
"""線上檔案自動檢查：下載線上網頁，比對它跟這個 repo 裡的檔案是不是一模一樣，並記錄伺服器實際送出的安全標頭。

    python3 tools/live_check.py <輸出資料夾>

由 GitHub Actions 每小時執行（.github/workflows/live-check.yml），結果放在 live-check 分支：
    LIVE-CHECK.md      給人看的結果
    live-check.json    機器可讀版
任何一頁不一致，或安全標頭不符合 public/_headers，結束代碼就是 1（那次排程會顯示失敗）。
只用 Python 標準函式庫。
"""
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
SITE = "https://tools.alphacurve.io"
REPO = "https://github.com/JamesShieh0510/id-watermark"
PAGES = [("/", "index.html", "/"), ("/watermark/", "watermark/index.html", "/watermark/*"),
         ("/hacker-game/", "hacker-game/index.html", "/hacker-game/*"),
         ("/reports/anthropic-agents/", "reports/anthropic-agents/index.html", "/reports/*")]
HEADERS = ["content-security-policy", "strict-transport-security", "x-content-type-options", "x-frame-options",
           "referrer-policy", "cross-origin-opener-policy", "cross-origin-resource-policy", "permissions-policy",
           "cache-control", "x-robots-tag", "set-cookie", "speculation-rules"]


def expected_headers():
    """讀 public/_headers，算出每個路徑應該拿到的標頭（Cloudflare 會套用所有符合的規則）。"""
    rules, cur = [], None
    for line in (PUBLIC / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            cur = (line.strip(), {})
            rules.append(cur)
        elif cur and ":" in line:
            k, v = line.strip().split(":", 1)
            cur[1][k.strip().lower()] = v.strip()
    return rules


def wanted_for(rules, path):
    out = {}
    for rule, hs in rules:
        if (rule.endswith("/*") and path.startswith(rule[:-1])) or rule == path:
            out.update(hs)
    return out


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"id-watermark-live-check (+{REPO})",
                                               "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        hs = {}
        for k, v in r.headers.items():
            k = k.lower()
            hs[k] = hs[k] + ", " + v if k in hs else v
        return r.status, r.read(), hs


def main() -> int:
    out_dir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "live-check-out")
    out_dir.mkdir(parents=True, exist_ok=True)
    rules = expected_headers()
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = ""
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    run = ""
    if os.environ.get("GITHUB_RUN_ID"):
        run = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    report = {"checked_at": now.isoformat().replace("+00:00", "Z"), "site": SITE, "source_commit": commit,
              "run_url": run, "pages": [], "ok": True}
    for path, src, rule in PAGES:
        page = {"url": SITE + path, "source_file": "public/" + src, "problems": []}
        source = (PUBLIC / src).read_bytes()
        page["source_sha256"] = hashlib.sha256(source).hexdigest()
        try:
            status, body, hs = fetch(SITE + path)
        except Exception as e:          # 連不上也要記錄下來
            page.update(status=None, live_sha256=None, same_as_source=False, headers={})
            page["problems"].append(f"下載失敗：{e}")
        else:
            page.update(status=status, live_sha256=hashlib.sha256(body).hexdigest())
            page["same_as_source"] = page["live_sha256"] == page["source_sha256"]
            page["headers"] = {k: hs.get(k) for k in HEADERS if hs.get(k) is not None}
            if status != 200:
                page["problems"].append(f"HTTP 狀態碼 {status}")
            if not page["same_as_source"]:
                page["problems"].append("線上檔案和原始碼不一樣")
            want = wanted_for(rules, path)
            for k, v in want.items():
                if k == "strict-transport-security":
                    continue            # Cloudflare 可能在網域層級另外設定，不當成錯誤
                if hs.get(k) != v:
                    page["problems"].append(f"標頭 {k} 跟 public/_headers 不一致")
            if "set-cookie" in hs:
                page["problems"].append("回應裡有 Set-Cookie")
            if "speculation-rules" in hs:
                page["problems"].append("回應裡有 Speculation-Rules（Cloudflare Speed Brain）")
        page["ok"] = not page["problems"]
        report["ok"] &= page["ok"]
        report["pages"].append(page)

    (out_dir / "live-check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        "# 線上檔案自動檢查結果",
        "",
        f"- 檢查時間（UTC）：{report['checked_at']}",
        f"- 結果：{'✅ 全部一致' if report['ok'] else '❌ 有不一致，請看下面'}",
        f"- 比對的原始碼版本：[{commit[:7]}]({REPO}/commit/{commit})" if commit else "- 比對的原始碼版本：（不明）",
        f"- 這次執行的紀錄：{run}" if run else "- 這次執行的紀錄：（本機執行）",
        "",
        "這份結果由 GitHub Actions 每小時自動產生（程式：`tools/live_check.py`、`.github/workflows/live-check.yml`），"
        "做法是從 GitHub 的機器下載線上網頁，計算 SHA-256，跟 repo 裡同一個檔案比對，並記錄伺服器實際送出的 HTTP 標頭。",
        "它只能證明「檢查當下」線上檔案和原始碼一樣，不能保證之後每次打開都一樣。",
        "",
    ]
    for page in report["pages"]:
        md += [f"## {page['url']}", "",
               f"- 原始碼：`{page['source_file']}`",
               f"- 原始碼 SHA-256：`{page['source_sha256']}`",
               f"- 線上 SHA-256：`{page.get('live_sha256')}`",
               f"- 一樣嗎：{'✅ 一樣' if page.get('same_as_source') else '❌ 不一樣'}",
               f"- 問題：{'、'.join(page['problems']) if page['problems'] else '沒有'}",
               "", "線上實際送出的安全標頭：", "", "```"]
        md += [f"{k}: {v}" for k, v in page.get("headers", {}).items()] or ["（無）"]
        md += ["```", ""]
    (out_dir / "LIVE-CHECK.md").write_text("\n".join(md), encoding="utf-8")
    print(f"{'OK' if report['ok'] else 'FAIL'} {report['checked_at']}")
    for page in report["pages"]:
        print(f"  {page['url']}  {'ok' if page['ok'] else page['problems']}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
