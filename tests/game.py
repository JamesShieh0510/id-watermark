#!/usr/bin/env python3
"""防駭互動遊戲測試：每一關的每個選項都走過，並檢查計分、勳章、隱私和版面。

    ~/video-work/.venv/bin/python tests/game.py            # 六段同時跑
    ~/video-work/.venv/bin/python tests/game.py levels     # 只跑一段：levels、medals、motion、voice、small、desktop
截圖存到 docs/game-*.png
"""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_game

PARTS = ("levels", "medals", "motion", "voice", "small", "desktop")
if len(sys.argv) < 2:
    procs = [subprocess.Popen([sys.executable, __file__, x], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for x in PARTS]
    for x, pr in zip(PARTS, procs):
        print(f"== {x}\n{pr.communicate()[0]}")
    sys.exit(max(pr.returncode != 0 for pr in procs))
PART = sys.argv[1]
if PART not in PARTS:
    sys.exit(f"沒有這一段：{PART}")

DOCS = ROOT / "docs"
SRC = json.loads(build_game.LEVELS.read_text(encoding="utf-8"))
DATA = json.loads(build_game.public_data(SRC))
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def level_of(p):
    name = p.inner_text("#levelName")
    return next(l for l in DATA["levels"] if l["name"] == name)


def no_overflow(p):
    return p.evaluate("document.documentElement.scrollWidth <= innerWidth && document.getElementById('layer').scrollWidth <= innerWidth")


def trap_count(lv):
    return 2 if lv["mode"] == "order" else len(lv["options"]) - 1


def option(p, lv, i):
    return p.locator(f"#play [data-i='{i}']")


def pick_right(p, lv):
    if lv["mode"] == "order":
        for n in range(len(lv["order"]["steps"])):
            p.click(f"#options [data-n='{n}']")
    else:
        p.click("#play [data-ok]")


def solve(p, misses, shots=None):
    """答一關：先錯 misses 次（不超過這關的錯誤選項數），再答對。回傳有沒有問題。"""
    lv = level_of(p)
    ok = no_overflow(p) and "示意" in p.inner_text("#mock .bar") and p.inner_text("#ask") == lv["ask"]
    ok &= all(t in p.inner_text("#story") for t in lv["talk"]) and p.is_visible("#keep")
    if shots:
        p.screenshot(path=f"{shots}/{lv['id']}-1.png", full_page=True)
    misses = min(misses, trap_count(lv))
    wrongs = [i for i, o in enumerate(lv.get("options", [])) if not o.get("ok")]
    for k in range(misses):
        if lv["mode"] == "order":
            o = {"hack": lv["order"]["hack"], "why": lv["order"]["wrong"]}
            p.click(f"#options [data-n='{len(lv['order']['steps']) - 1}']")
        else:
            o = lv["options"][wrongs[k]]
            option(p, lv, wrongs[k]).click()
        for a in range(3):
            ok &= p.inner_text("#caption") == o["hack"][a] and p.get_attribute("#layerSlot .scene", "data-act") == str(a + 1)
            ok &= p.get_attribute("#layerSlot .scene", "id") == "sc-" + lv["outcome"]["type"]
            if shots and k == 0 and a == 2:
                p.wait_for_timeout(50); p.screenshot(path=f"{shots}/{lv['id']}-2.png")
            p.click("#nextAct")
        ok &= p.inner_text("#why") == o["why"] and "得手" in p.inner_text("#layerTitle") and not p.is_visible("#lesson")
        ok &= no_overflow(p) and p.inner_text("#money") == f"{lv['outcome']['to']:,}"
        p.click("#go")
        ok &= lv["mode"] == "order" or option(p, lv, wrongs[k]).is_disabled()
    pick_right(p, lv)
    want = lv["order"]["why"] if lv["mode"] == "order" else next(o["why"] for o in lv["options"] if o.get("ok"))
    ok &= p.inner_text("#why") == want and p.inner_text("#principle") == lv["principle"] and lv["thanks"] in p.inner_text("#thanks")
    ok &= p.is_visible("#fact") == bool(lv.get("fact")) and "擋下來了" in p.inner_text("#layerTitle") and no_overflow(p)
    if shots:
        p.screenshot(path=f"{shots}/{lv['id']}-3.png")
    p.click("#go")
    return ok


def seed(p, misses, now=None, tried=()):
    """直接寫入存檔再重新整理，不用每次從頭玩。"""
    p.evaluate("d => localStorage.setItem('hacker-game', JSON.stringify(d))", {"misses": misses, "now": now, "tried": list(tried)})
    p.goto("about:blank"); p.goto(URL)


s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, str(ROOT / "tools" / "serve.py"), str(port)], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
URL = f"http://127.0.0.1:{port}/hacker-game/"
try:
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close(); break
        except OSError:
            time.sleep(0.1)
    check("levels.json 格式和內容檢查", not build_game.validate(SRC))
    check("頁面裡的關卡和 CSP hash 是最新的", subprocess.run([sys.executable, str(ROOT / "tools/build_game.py"), "--check"], capture_output=True).returncode == 0)
    bad = json.loads(json.dumps(SRC)); bad["levels"][0]["talk"] = ["請到 example.com"]
    check("內容檢查擋得住網域", bool(build_game.validate(bad)))
    bad = json.loads(json.dumps(SRC)); bad["levels"][0]["rank"] = bad["levels"][1]["rank"]
    check("內容檢查擋得住重複排名", bool(build_game.validate(bad)))
    swap = json.loads(json.dumps(SRC))
    r1 = next(l for l in swap["levels"] if l["rank"] == 1); r2 = next(l for l in swap["levels"] if l["rank"] == 2)
    r1["rank"], r2["rank"] = 2, 1
    check("只改 rank 就會換順序", json.loads(build_game.public_data(swap))["levels"][0]["id"] == r2["id"])

    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:
            b = pw.chromium.launch(channel="chrome", headless=True)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, accept_downloads=True, reduced_motion="reduce")
        ctx.add_init_script("window.__csp=[];document.addEventListener('securitypolicyviolation',e=>__csp.push(e.violatedDirective+' '+e.blockedURI))")
        p = ctx.new_page()
        errs, reqs = [], []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("request", lambda r: reqs.append(r.url))
        resp = p.goto(URL)
        csp = resp.headers.get("content-security-policy", "")
        check("CSP 標頭只有一條，禁止連線和表單", csp.count("default-src") == 1 and "connect-src 'none'" in csp and "form-action 'none'" in csp)
        check("首頁沒有左右捲動", no_overflow(p))
        check("沒有任何輸入欄位、頁面沒有公司署名", p.locator("input,textarea,select,form").count() == 0 and "艾菲肯" not in p.content())
        p.screenshot(path=str(DOCS / "game-home.png"), full_page=True)
        L = DATA["levels"]
        N = len(L)
        if PART == "levels":
            ctx.set_offline(True)
            p.click("#startButtons button")
            check("第一關也看得到保存按鈕；還沒過關時不顯示勳章", p.is_visible("#keep"))
            p.click("#keep")
            check("沒過關就按保存 → 提示先過一關", "還沒有勳章" in p.inner_text("#resultTitle") and not p.is_visible("#medal"))
            p.click("#resume")
            shots = os.environ.get("GAME_SHOTS")     # 設定這個資料夾，就會存下每一關的截圖
            for i, l in enumerate(L):      # 錯的全選過，再選對：每個選項都走到
                check(f"第 {i + 1} 關：{l['name']}（{l['mode']}、{l['outcome']['type']}）", level_of(p)["id"] == l["id"] and solve(p, 2, shots))
            p.wait_for_selector("#medal[src^=blob]")
            total = sum([100, 40, 10][trap_count(l)] for l in L)
            check("連續闖完全部關卡，全部選錯過 → 資安新芽", "資安新芽" in p.inner_text("#resultTitle") and f"{total} 分" in p.get_attribute("#medal", "alt"), p.get_attribute("#medal", "alt"))
            p.click("#resume")
            check("全破後再玩一次，分數歸零", p.inner_text("#hudScore") == "0" and level_of(p)["id"] == L[0]["id"])

        if PART == "medals":
            for wrongs in (0, 4, 5, 12, 13, N):
                seed(p, {l["id"]: int(i < wrongs) for i, l in enumerate(L)})
                p.click("#startButtons button >> nth=0")
                p.wait_for_selector("#medal[src^=blob]")
                pct = (N * 100 - wrongs * 60) / N
                want = next(m["name"] for m in DATA["medals"] if pct >= m["min"])
                check(f"錯 {wrongs} 關 → {pct:.1f}% → {want}", want in p.inner_text("#resultTitle"), p.inner_text("#resultTitle"))
                p.wait_for_timeout(200)
                if wrongs in (0, N):
                    p.screenshot(path=str(DOCS / f"game-medal-{'expert' if not wrongs else 'helper'}.png"), full_page=True)

            # 中途離開：過 3 關（錯 0、1、0），第 4 關先錯一次
            p.evaluate("localStorage.clear()"); p.goto("about:blank"); p.goto(URL)
            p.click("#startButtons button")
            for t in (0, 1, 0):
                solve(p, t)
            lv = level_of(p)
            trap = next(i for i, o in enumerate(lv["options"]) if not o.get("ok"))
            option(p, lv, trap).click()
            p.goto("about:blank"); p.goto(URL)      # 動畫播到一半直接關掉
            check("重新打開：顯示從第 4 關繼續和重新開始", "從第 4 關繼續" in p.inner_text("#startButtons") and "重新開始" in p.inner_text("#startButtons"))
            p.screenshot(path=str(DOCS / "game-resume.png"), full_page=True)
            p.click("#startButtons button >> nth=0")
            check("接回第 4 關：分數還在，選錯過的選項還是鎖住", level_of(p)["id"] == lv["id"] and p.inner_text("#hudScore") == "240"
                  and option(p, lv, trap).is_disabled())
            p.screenshot(path=str(DOCS / "game-level-save.png"), full_page=True)
            p.click("#keep")
            p.wait_for_selector("#medal[src^=blob]"); p.wait_for_timeout(200)
            check("中途成果：80% → 駭客剋星，已過 3 關", "目前是「駭客剋星」" in p.inner_text("#resultTitle") and "已過 3 關" in p.get_attribute("#medal", "alt"))
            p.screenshot(path=str(DOCS / "game-share.png"), full_page=True)
            with p.expect_download() as d:
                p.click("#save")
            check("成果圖片可以下載", d.value.suggested_filename.endswith(".png") and pathlib.Path(d.value.path()).stat().st_size > 20000)
            p.evaluate("""() => { window.__shared = []; window.__copied = [];
                Object.defineProperty(navigator, 'canShare', {value: () => true, configurable: true});
                Object.defineProperty(navigator, 'share', {value: async d => { __shared.push([d.text, (d.files || []).length]); }, configurable: true});
                Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => { __copied.push(t); }}, configurable: true}); }""")
            p.click("#share"); p.wait_for_timeout(100)
            shared = p.evaluate("__shared")
            check("分享給朋友：附圖片，網址不帶我的進度", len(shared) == 1 and shared[0][1] == 1 and "駭客剋星" in shared[0][0] and "#p=" not in shared[0][0], str(shared))
            p.click("#transfer"); p.wait_for_timeout(100)
            link = p.evaluate("__copied")[0]
            check("換裝置連結：進度在 # 後面，沒有其他參數", "/hacker-game/#p=" in link and "?" not in link, link)
            p.click("#resume")
            pick_right(p, lv); p.click("#go")
            p.click("#keep"); p.click("#home")
            check("保存後可以回首頁再接著玩", "從第 5 關繼續" in p.inner_text("#startButtons"))

            frag = link.split("#", 1)[1]
            c3 = b.new_context(viewport={"width": 390, "height": 844}); q = c3.new_page()
            q.on("pageerror", lambda e: errs.append(str(e)))
            q.goto(URL + "#" + frag)
            check("新裝置打開連結：可以從第 4 關繼續", "從第 4 關繼續" in q.inner_text("#startButtons"))
            q.click("#startButtons button >> nth=0")
            check("新裝置接上分數，網址清乾淨", q.inner_text("#hudScore") == "240" and "#" not in q.url)
            for junk in ("#p=zzz", "#p=%3Cimg%3E", "#p=" + "zz1" * 50, "#p=000"):
                q.evaluate("localStorage.clear()"); q.goto("about:blank"); q.goto(URL + junk)
                check(f"亂改的連結不會壞：{junk[:14]}", "開始闖關" in q.inner_text("#startButtons"))
            for junk in ("壞掉", "null", '{"misses":{"clickfix":99,"nope":1},"tried":"x"}'):
                q.evaluate("t => localStorage.setItem('hacker-game', t)", junk); q.goto("about:blank"); q.goto(URL)
                check(f"壞掉的存檔不會壞：{junk[:14]}", "開始闖關" in q.inner_text("#startButtons"))
            c3.close()
            p.goto("about:blank"); p.goto(URL + "#" + frag)
            t = p.inner_text("#startButtons")
            check("兩邊都有進度：讓玩家自己選，不會直接蓋掉", "連結裡的進度：從第 4 關" in t and "這台裝置的進度：從第 5 關" in t, t)
            p.goto("about:blank"); p.goto(URL)
            p.click("#startButtons button >> nth=-1")
            check("重新開始要按兩次才清除", p.is_visible("#start") and "再按一次" in p.inner_text("#startButtons"))
            p.click("#startButtons button >> nth=-1")
            check("重新開始後從第 1 關、0 分", level_of(p)["id"] == L[0]["id"] and p.inner_text("#hudScore") == "0")

            c4 = b.new_context(); c4.add_init_script("Storage.prototype.setItem = () => { throw new DOMException('x', 'QuotaExceededError'); }")
            q = c4.new_page(); q.goto(URL); q.click("#startButtons button"); solve(q, 0); q.click("#keep")
            check("瀏覽器不能存檔時照樣能玩，並請玩家改用連結", "不讓網頁存進度" in q.inner_text("#saveMsg") and q.is_visible("#transfer"))
            c4.close()
            codes = p.evaluate("""ids => ids.map(id => { let n = 7; for (const c of id) n = (n * 31 + c.charCodeAt(0)) % 1296; return n; })""", [l["id"] for l in SRC["levels"]])
            check("每一關的短碼都不重複", len(set(codes)) == len(codes))

            # 連擊：連續三關第一次就答對
            for _ in range(3):
                solve(p, 0)
            check("連擊加分：100＋120＋120", p.inner_text("#hudScore") == "340" and "×3" in p.inner_text("#hudCombo"), p.inner_text(".hud"))
            p.click("#keep"); p.click("#home")
            p.click("#prefSound"); p.click("#prefTimer")
            check("音效預設關、限時預設開，都可以切換", "音效：開" in p.inner_text("#prefSound") and "限時挑戰：關" in p.inner_text("#prefTimer"))
            check("地圖：過關的關卡會顯示角色", p.locator("#map li").count() == N and p.locator("#map li.clean").count() == 3 and p.locator("#map li.now").count() == 1)
            p.screenshot(path=str(DOCS / "game-map.png"), full_page=True)

        if PART == "motion":               # 一般動態效果：過場、限時、動畫自動播放
            m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            q = m.new_page(); q.on("pageerror", lambda e: errs.append(str(e))); q.goto(URL)
            q.click("#prefSound")
            q.click("#startButtons button")
            q.wait_for_timeout(500); q.screenshot(path=str(DOCS / "game-curtain.png"))
            lv = level_of(q)
            option(q, lv, next(i for i, o in enumerate(lv["options"]) if not o.get("ok"))).click()   # 會等過場結束
            for a in (1, 2, 3):
                q.wait_for_selector(f"#layerSlot .scene[data-act='{a}']")
                q.wait_for_timeout(1500)
                q.screenshot(path=str(DOCS / f"game-hack-{a}.png"))
            q.wait_for_selector("#outcome:not(.hidden)", timeout=8000)
            check("不按任何按鈕，三幕動畫會自動播完", True)
            q.screenshot(path=str(DOCS / "game-hacked.png"))
            q.click("#go"); q.click("#play [data-ok]")
            q.wait_for_timeout(700); q.screenshot(path=str(DOCS / "game-win.png"))
            i = next(i for i, l in enumerate(L) if l.get("seconds") == 15)
            seed(q, {l["id"]: 0 for l in L[:i]})
            q.click("#startButtons button >> nth=0")
            check("限時關卡會顯示倒數", q.is_visible("#timer"))
            q.wait_for_selector("#layer:not(.hidden)", timeout=25000)
            check("時間到 → 播放時間到的結果", q.inner_text("#caption") == L[i]["timeout"]["hack"][0])
            for _ in range(3):
                q.click("#nextAct")
            check("時間到的標題和說明", "時間到" in q.inner_text("#layerTitle") and q.inner_text("#why") == L[i]["timeout"]["why"])
            q.click("#go")
            check("重試時不再限時", not q.is_visible("#timer"))
            q.reload(); q.click("#startButtons button >> nth=0")
            check("重新整理也不會拿回倒數機會（錯誤次數有存）", not q.is_visible("#timer"))
            m.close()
        if PART == "voice":
            check("聲音預設關閉，開頭有標示 AI 合成", "語音和音效：關" in p.inner_text("#prefSound") and "語音為 AI 合成" in p.inner_text("#start"))
            p.click("#startButtons button"); p.wait_for_timeout(300)
            check("沒開聲音時不會下載任何語音", not any("/voice/" in u for u in reqs))
            heard = lambda: [u.split("/voice/")[1] for u in reqs if "/voice/" in u]
            files = lambda l, *kinds: [v["f"] for v in l["voice"] if v["e"].startswith(kinds)]
            p.click("#mute")
            check("關卡裡可以打開聲音，正在說話的泡泡會標示", p.locator("#story .bubble.speaking").count() == 1)
            p.wait_for_selector("#story:not(:has(.speaking))", timeout=20000)   # 等到念完
            got = heard()
            check("照順序念完角色的兩句話", [g[2:] for g in got] == files(L[0], "talk") and not p.locator(".speaking").count(), str(got))
            pick_right(p, L[0]); p.wait_for_selector("#thanks .speaking", timeout=10000)
            p.screenshot(path=str(DOCS / "game-voice.png"))
            got = heard()[2:]
            check("答對：駭客反應＋角色道謝", [g[2:] for g in got] == [DATA["voice"][2]["f"]] + files(L[0], "thanks"), str(got))
            saved = p.evaluate("JSON.parse(localStorage.getItem('hacker-game')).voices")
            check("每個角色都抽到 A 或 B", set(saved) == {*DATA["cast"], "scammer", "hacker"} and set(saved.values()) <= {"A", "B"}, str(saved))
            check("播的就是抽到的那個聲音", all(g[0] == saved[g.split("_")[1]] for g in heard()), str(heard()))
            for flip in "AB":                    # 存檔裡的聲音要照用，不會重抽
                p.evaluate("v => { const d = JSON.parse(localStorage.getItem('hacker-game')); for (const k in d.voices) d.voices[k] = v; localStorage.setItem('hacker-game', JSON.stringify(d)); }", flip)
                p.goto("about:blank"); p.goto(URL); n = len(heard())
                p.click("#prefSound"); p.click("#startButtons button >> nth=0"); p.wait_for_timeout(500)
                check(f"繼續玩時沿用存檔的聲音（{flip}）", heard()[n:] and all(g.startswith(flip) for g in heard()[n:]), str(heard()[n:]))
            wrong = next(i for i, o in enumerate(L[1]["options"]) if not o.get("ok"))
            option(p, L[1], wrong).click()
            check("選了答案，角色就不再說話", not p.locator(".speaking").count())
            p.click("#nextAct"); p.click("#nextAct"); p.wait_for_timeout(300)
            check("第三幕駭客會說話", "common_hacker" in heard()[-1])
            i = next(i for i, l in enumerate(L) if l["id"] == "fake-call")
            seed(p, {l["id"]: 0 for l in L[:i]}); n = len(heard())
            p.click("#prefSound"); p.click("#startButtons button >> nth=0"); p.wait_for_timeout(1500)
            check("限時關卡：說話時還沒開始倒數", not p.is_visible("#timer"))
            p.wait_for_selector("#timer:not(.hidden)", timeout=25000)
            check("說完（含假客服）才開始倒數", [g[2:] for g in heard()[n:]] == files(L[i], "talk", "caption"), str(heard()[n:]))
            p.click("#keep"); p.click("#resume"); p.wait_for_timeout(300); p.click("#mute"); p.wait_for_timeout(100)
            check("說到一半關掉聲音：馬上安靜並開始倒數", not p.locator(".speaking").count() and p.is_visible("#timer"))
            script = json.loads(build_game.VOICE.read_text(encoding="utf-8"))["lines"]
            urls = [f"voice/{v}/{x['file']}" for v in "AB" for x in script]
            broken = p.evaluate("""async us => (await Promise.all(us.map(u => new Promise(r => { const a = new Audio(); a.preload = 'metadata';
                a.onloadedmetadata = () => r(a.duration > 0.3 ? null : u); a.onerror = () => r(u); a.src = u; setTimeout(() => r(u), 20000); })))).filter(Boolean)""", urls)
            check(f"{len(urls)} 個語音檔在瀏覽器裡都能載入", not broken, str(broken[:5]))
            bad = json.loads(json.dumps(SRC)); bad["levels"][0]["thanks"] += "改字"
            check("畫面改字、語音沒改，建置會擋下", len(build_game.validate_voice(bad)) == 1)
        store = p.evaluate("[Object.keys(localStorage), Object.keys(JSON.parse(localStorage.getItem('hacker-game') || '{}')), sessionStorage.length, document.cookie.length]")
        check("只存遊戲進度，沒有其他資料和 cookie", store[0] in ([], ["hacker-game"]) and set(store[1]) <= {"misses", "now", "tried", "voices"} and store[2:] == [0, 0], str(store))
        check("只連自己的網站，進度沒有送出去", all(u.startswith((URL, "blob:", "about:")) and "#p=" not in u.replace(URL + "#p=", "") for u in reqs), str(reqs))
        check("沒有錯誤、沒有 CSP 違規", not errs and not p.evaluate("__csp.length"), str(errs))

        # 小手機、電腦、減少動態效果
        for w, hgt, tag in ((320, 568, "small"), (1280, 800, "desktop")):
            if tag != PART:
                continue
            c2 = b.new_context(viewport={"width": w, "height": hgt}, reduced_motion="reduce")
            q = c2.new_page(); q.goto(URL)
            ok = no_overflow(q)
            q.click("#startButtons button")
            for _ in DATA["levels"]:
                ok &= solve(q, 1)
            ok &= no_overflow(q)
            q.click("#home")
            ok &= no_overflow(q)
            check(f"{w}px 寬：全部關卡沒有左右捲動", ok)
            if tag == "desktop":
                q.evaluate("localStorage.clear()"); q.reload(); q.click("#startButtons button"); q.screenshot(path=str(DOCS / "game-desktop.png"))
                q.locator("#play [data-i]:not([data-ok])").first.click(); q.wait_for_timeout(5600)
                check("減少動態效果時，動畫不會自動跳下一幕", q.get_attribute("#layerSlot .scene", "data-act") == "1")
            c2.close()
        b.close()
finally:
    srv.terminate()
print(f"\n{'全部通過' if not fails else '失敗 ' + str(len(fails)) + ' 項：' + '、'.join(fails)}")
sys.exit(1 if fails else 0)
