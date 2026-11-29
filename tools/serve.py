#!/usr/bin/env python3
"""本機預覽伺服器：跟 python3 -m http.server 一樣，但會套用 public/_headers，
讓本機測到的 CSP 跟 Cloudflare Pages 上線後一致。只用標準函式庫。

    python3 tools/serve.py [port]

模擬 Cloudflare Pages 的行為：
- 規則路徑完全相同，或結尾是 /* 且前綴相同，就套用；符合多條規則時全部套用
- 找不到的路徑回 404.html
"""
import functools
import http.server
import pathlib
import sys

PUBLIC = pathlib.Path(__file__).resolve().parent.parent / "public"


def load_rules():
    rules, cur = [], None
    for line in (PUBLIC / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            cur = (line.strip(), [])
            rules.append(cur)
            continue
        if cur and ":" in line:
            k, v = line.strip().split(":", 1)
            cur[1].append((k.strip(), v.strip()))
    return rules


def matches(rule: str, path: str) -> bool:
    if rule.endswith("/*"):
        return path.startswith(rule[:-1])
    return path == rule


class Handler(http.server.SimpleHTTPRequestHandler):
    rules = load_rules()
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json"}

    def end_headers(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        seen = {}
        for rule, hs in self.rules:
            if matches(rule, path):
                for k, v in hs:
                    if k == "Strict-Transport-Security":
                        continue
                    # Cloudflare 會把同名標頭的值用逗號合併
                    seen[k] = seen[k] + ", " + v if k in seen else v
        for k, v in seen.items():
            self.send_header(k, v)
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code == 404 and (PUBLIC / "404.html").exists():
            body = (PUBLIC / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, fmt, *args):
        sys.stderr.write("[serve] " + (fmt % args) + "\n")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    h = functools.partial(Handler, directory=str(PUBLIC))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), h) as s:
        print(f"http://127.0.0.1:{port}/")
        s.serve_forever()
