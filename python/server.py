#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
server.py - Server web ringan (hanya pustaka standar Python) untuk Automata Engine.

* Menyajikan antarmuka web di folder ../web
* GET  /api/ping            -> memastikan backend Python aktif
* GET  /api/configs         -> daftar mesin pada folder ../config
* POST /api/run             -> {config, input}      -> hasil simulasi (engine Python)
* POST /api/convert         -> {config}             -> DFA hasil subset construction
* POST /api/minimize        -> {config}             -> DFA minimal + laporan

Jalankan:  python server.py [port]     lalu buka http://127.0.0.1:8000
"""
import argparse, json, os, sys, mimetypes, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from automata_engine import Automaton, AutomatonError
from urllib.parse import unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.abspath(os.path.join(HERE, "..", "web"))
CONFIG = os.path.abspath(os.path.join(HERE, "..", "config"))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/ping":
            return self._send(200, {"ok": True, "engine": "python"})
        if path == "/api/configs":
            items = []
            for f in sorted(os.listdir(CONFIG)):
                if f.endswith(".json"):
                    with open(os.path.join(CONFIG, f), encoding="utf-8") as fh:
                        items.append({"file": f, "config": json.load(fh)})
            return self._send(200, items)
        rel = "index.html" if path in ("/", "") else unquote(path).lstrip("/")
        if "\0" in rel:
            return self._send(404, {"error": "tidak ditemukan"})
        full = os.path.abspath(os.path.join(WEB, rel))
        try:
            inside_web = os.path.commonpath((WEB, full)) == WEB
        except ValueError:
            inside_web = False
        if not inside_web or not os.path.isfile(full):
            return self._send(404, {"error": "tidak ditemukan"})
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as fh:
            self._send(200, fh.read(), ctype + ("; charset=utf-8" if ctype.startswith("text") or "javascript" in ctype else ""))

    def do_POST(self):
        if self.path not in ("/api/run", "/api/convert", "/api/minimize"):
            return self._send(404, {"error": "endpoint tidak dikenal"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n < 0 or n > 2_000_000:
                return self._send(413, {"error": "ukuran permintaan tidak valid atau terlalu besar"})
            data = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            if not isinstance(data, dict):
                raise AutomatonError("Isi permintaan harus berupa objek JSON.")
            m = Automaton(data["config"])
            if self.path == "/api/run":
                return self._send(200, m.run(data.get("input", "")))
            if self.path == "/api/convert":
                return self._send(200, m.to_dfa().cfg)
            if self.path == "/api/minimize":
                mm, rep = m.minimize()
                rep["distinguishable"] = [[list(k), v] for k, v in rep["distinguishable"]]
                rep["indistinguishable"] = [list(p) for p in rep["indistinguishable"]]
                return self._send(200, {"config": mm.cfg, "report": rep})
        except (AutomatonError, KeyError, json.JSONDecodeError, UnicodeDecodeError, ValueError) as e:
            self._send(400, {"error": str(e)})

    def log_message(self, fmt, *args):
        sys.stderr.write("[server] " + fmt % args + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Server web Automata Engine")
    parser.add_argument("port", nargs="?", type=int, default=8000)
    parser.add_argument("--open", action="store_true", help="buka aplikasi di browser")
    args = parser.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Automata Engine berjalan di {url}  (Ctrl+C untuk berhenti)", flush=True)
    if args.open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
