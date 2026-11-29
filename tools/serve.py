#!/usr/bin/env python3
"""本機預覽伺服器：跟 python3 -m http.server 一樣，但會套用 public/_headers，
讓本機測到的 CSP 跟 Cloudflare Pages 上線後一致。只用標準函式庫。

    python3 tools/serve.py [port]
"""
import functools
import http.server
import pathlib
import sys

PUBLIC = pathlib.Path(__file__).resolve().parent.parent / "public"


def load_headers():
    headers, active = [], False
    for line in (PUBLIC / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            active = line.strip() == "/*"   # 這個專案只用 /* 一條規則
            continue
        if active and ":" in line:
            k, v = line.strip().split(":", 1)
            headers.append((k.strip(), v.strip()))
    return headers


class Handler(http.server.SimpleHTTPRequestHandler):
    extra = load_headers()
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json"}

    def end_headers(self):
        for k, v in self.extra:
            if k != "Strict-Transport-Security":
                self.send_header(k, v)
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("[serve] " + (fmt % args) + "\n")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    h = functools.partial(Handler, directory=str(PUBLIC))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), h) as s:
        print(f"http://127.0.0.1:{port}/")
        s.serve_forever()
