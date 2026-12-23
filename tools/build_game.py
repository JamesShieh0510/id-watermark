#!/usr/bin/env python3
"""把 game/levels.json 檢查一遍，嵌進 public/hacker-game/index.html，再更新 CSP hash。

    python3 tools/build_game.py           # 改過關卡或遊戲頁面後跑一次
    python3 tools/build_game.py --check   # 只檢查，不寫入

關卡順序：rank 1–10 是「十大攻擊手法」，照數字排；rank 是 null 的接在後面，依 chapter（more、vibe）分章，
章內照檔案裡的順序。換排名只要改 rank。"enabled": false 的關卡不會放進頁面。只用標準函式庫。
"""
import json
import pathlib
import re
import sys

import update_csp

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEVELS = ROOT / "game" / "levels.json"
VOICE = ROOT / "game" / "voice-script.json"
VOICE_DIR = ROOT / "public" / "hacker-game" / "voice"
PAGE = ROOT / "public" / "hacker-game" / "index.html"
DATA_RE = re.compile(r'(<script type="application/json" id="levels">).*?(</script>)', re.S)

# 每種畫面元件需要的欄位；要跟 index.html 的 BLOCKS 一致
BLOCKS = {"heading": ["text"], "text": ["text"], "check": ["text"], "field": ["text"], "file": ["text"],
          "code": ["text"], "address": ["text"], "message": ["from", "text"], "push": ["title", "text", "time"],
          "call": ["name", "text"], "caption": ["text"], "face": ["name", "text"], "keys": ["items"],
          "permissions": ["items"], "perm": ["text"], "result": ["title", "text"], "snippet": ["lines"],
          "line": ["text"], "toggle": ["text"], "alert": ["text"], "tag": ["text"], "clock": ["text"], "qr": []}
STAGES = {"browser", "settings", "chat", "meet", "ide", "paper", "call", "lock", "compare"}
OUTCOMES = {"steal", "takeover", "remote", "leak", "bill", "nosignal", "public", "robot"}

# 玩家看得到的內容不能有真實可用的網址、網域、IP 或指令（sources 欄位不會放進頁面，不受限）
BANNED = [
    (r"https?:|www\.|://", "網址"),
    (r"[a-z0-9-]+\.(com|net|org|io|tw|cn|ru|xyz|top|info|app|dev|co|me|cc|shop|site|online)\b", "網域"),
    (r"\b\d{1,3}(\.\d{1,3}){3}\b", "IP 位址"),
    (r"powershell|pwsh|cmd(\.exe|\s*/)|mshta|rundll32|regsvr32|certutil|bitsadmin|wscript|osascript|"
     r"\b(curl|wget|bash|invoke-\w+|iex)\b|\.(exe|ps1|bat|vbs|hta|sh|apk)\b", "指令或執行檔"),
]


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def validate(data):
    errs = []
    medals = data["medals"]
    mins = [m["min"] for m in medals]
    if mins != sorted(mins, reverse=True) or mins[-1] != 0:
        errs.append("medals 要由高到低排，最後一個 min 要是 0（每個人都有勳章）")
    ids = [lv.get("id") for lv in data["levels"]]
    if len(ids) != len(set(ids)):
        errs.append("關卡 id 重複")
    ranks = [lv["rank"] for lv in data["levels"] if lv.get("rank") is not None and lv.get("enabled")]
    if len(ranks) != len(set(ranks)) or any(type(r) is not int or not 1 <= r <= 10 for r in ranks):
        errs.append("rank 要是 1–10 的整數，不能重複；十大以外請填 null")
    chapters = {c["id"] for c in data["chapters"]}
    if not any(lv.get("enabled") for lv in data["levels"]):
        errs.append("沒有啟用任何關卡")
    for lv in data["levels"]:
        e = lambda msg: errs.append(f"[{lv.get('id')}] {msg}")
        missing = [k for k in ("id", "name", "who", "when", "talk", "stage", "title", "ask", "mode", "outcome",
                               "thanks", "principle", "defense", "sources") if not lv.get(k)]
        if missing:
            e(f"缺少欄位 {missing}")
            continue
        if lv.get("rank") is None and lv.get("chapter") not in chapters - {"top"}:
            e(f"rank 是 null 時，chapter 要是 {sorted(chapters - {'top'})}")
        if lv["who"] not in data["cast"]:
            e(f"沒有這個角色 {lv['who']}")
        if lv["stage"] not in STAGES:
            e(f"stage 要是 {sorted(STAGES)}")
        out = lv["outcome"]
        if out.get("type") not in OUTCOMES or not out.get("label") or not all(type(out.get(k)) is int for k in ("from", "to")):
            e(f"outcome 要有 type（{sorted(OUTCOMES)}）、label、from、to")
        for b in lv.get("blocks", []) + [o["block"] for o in lv.get("options", []) if o.get("block")]:
            if b.get("type") not in BLOCKS:
                e(f"不認識的畫面元件 {b.get('type')}")
            elif [k for k in BLOCKS[b["type"]] if not b.get(k)]:
                e(f"畫面元件 {b['type']} 要有 {BLOCKS[b['type']]}")
        hacks = []
        if lv["mode"] == "order":
            o = lv.get("order", {})
            if len(o.get("steps", [])) < 3 or not o.get("why") or not o.get("wrong"):
                e("order 要有至少三個 steps、why、wrong")
            hacks.append(o.get("hack"))
        elif lv["mode"] in ("choice", "spot"):
            opts = lv.get("options", [])
            if sum(bool(o.get("ok")) for o in opts) != 1 or len(opts) not in (2, 3):
                e("要有二或三個選項，剛好一個正確（ok: true）")
            for o in opts:
                if not o.get("text") or not o.get("why") or (lv["mode"] == "spot") != bool(o.get("block")):
                    e(f"選項「{o.get('text')}」要有 text、why；只有 spot 關卡要有 block")
                if not o.get("ok"):
                    hacks.append(o.get("hack"))
        else:
            e("mode 要是 choice、spot 或 order")
        if lv.get("seconds"):
            hacks.append(lv.get("timeout", {}).get("hack"))
            if lv["mode"] != "choice" or not lv.get("timeout", {}).get("why"):
                e("限時只能用在 choice，而且要有 timeout（hack、why）")
        if any(not h or len(h) != 3 for h in hacks):
            e("每個失敗結果都要有三幕 hack")
        if lv.get("fact") and not (lv["fact"].get("text") and lv["fact"].get("source")):
            e("fact 要有 text 和 source")
        for s in strings({k: v for k, v in lv.items() if k != "sources"}):
            for pat, what in BANNED:
                if re.search(pat, s, re.I):
                    e(f"內容疑似有{what}：{s}")
    return errs


def screen_text(lv, event):
    """語音清單的 event（talk[0]、caption[1]、thanks）對應到畫面上的哪句話。"""
    name, _, i = event.rstrip("]").partition("[")
    texts = {"talk": lv["talk"], "thanks": [lv["thanks"]],
             "caption": [b["text"] for b in lv.get("blocks", []) if b["type"] == "caption"]}.get(name, [])
    return texts[int(i or 0)] if int(i or 0) < len(texts) else None


def validate_voice(data):
    """語音要跟畫面上的字一致，而且 A、B 兩版的檔案都在。"""
    levels, errs = {lv["id"]: lv for lv in data["levels"]}, []
    for x in json.loads(VOICE.read_text(encoding="utf-8"))["lines"]:
        if x["level"] != "common" and (x["level"] not in levels or screen_text(levels[x["level"]], x["event"]) != x["screen"]):
            errs.append(f"[語音] {x['file']} 跟畫面上的字不一樣，要重新配音")
        errs += [f"[語音] 缺少 {v}/{x['file']}" for v in "AB" if not (VOICE_DIR / v / x["file"]).is_file()]
    return errs


def public_data(data):
    """放進頁面的資料：只留啟用的關卡，照章節和排名排好，去掉內部欄位。"""
    order = [c["id"] for c in data["chapters"]]
    voice = {}
    for x in json.loads(VOICE.read_text(encoding="utf-8"))["lines"]:
        voice.setdefault(x["level"], []).append({"e": x["event"], "c": x["character"], "f": x["file"]})
    levels = []
    for lv in data["levels"]:
        if lv.get("enabled"):
            out = {k: v for k, v in lv.items() if k not in ("enabled", "sources", "rank")}
            out["chapter"] = "top" if lv.get("rank") else lv["chapter"]
            out["voice"] = voice.get(lv["id"], [])
            levels.append((order.index(out["chapter"]), lv.get("rank") or 0, out))
    levels = [x[2] for x in sorted(levels, key=lambda x: x[:2])]     # 排序是穩定的，同章照檔案順序
    used = {lv["chapter"] for lv in levels}
    text = json.dumps({"chapters": [c for c in data["chapters"] if c["id"] in used],
                       "cast": data["cast"], "medals": data["medals"], "voice": voice["common"], "levels": levels}, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c")


def embed(html, payload):
    new, n = DATA_RE.subn(lambda m: m.group(1) + payload + m.group(2), html)
    if n != 1:
        raise SystemExit("index.html 裡要剛好有一個 levels 資料區塊")
    return new


def main() -> int:
    data = json.loads(LEVELS.read_text(encoding="utf-8"))
    errs = validate(data) or validate_voice(data)
    if errs:
        print("\n".join("✗ " + e for e in errs))
        return 1
    html = PAGE.read_text(encoding="utf-8")
    new = embed(html, public_data(data))
    on = sum(bool(lv.get("enabled")) for lv in data["levels"])
    print(f"關卡 {on} 關啟用，{len(data['levels']) - on} 關備用")
    if "--check" in sys.argv:
        if new != html:
            print("頁面裡的關卡過期，請跑 python3 tools/build_game.py")
            return 1
    else:
        PAGE.write_text(new, encoding="utf-8")
    return update_csp.main()


if __name__ == "__main__":
    sys.exit(main())
