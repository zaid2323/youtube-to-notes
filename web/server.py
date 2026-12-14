"""Serve the local interface and forward generation to the n8n webhook."""

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fetch_transcript import extract_video_id


class Handler(BaseHTTPRequestHandler):
    assets = {
        "/": ("index.html", "text/html"),
        "/style.css": ("style.css", "text/css"),
        "/app.js": ("app.js", "text/javascript"),
    }

    def send_content(self, status, mime, data):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, result):
        self.send_content(status, "application/json", json.dumps(result).encode("utf-8"))

    def do_GET(self):
        asset = self.assets.get(self.path)
        if not asset:
            self.send_error(404)
            return
        name, mime = asset
        self.send_content(200, mime, Path(__file__).with_name(name).read_bytes())

    def do_POST(self):
        if self.path != "/api/notes":
            self.send_error(404)
            return
        expected_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        if host not in expected_hosts or (origin and origin != f"http://{host}"):
            self.send_json(403, {"error": "Ouvre l’interface depuis son adresse locale."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Le formulaire attend du JSON."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            video_id = extract_video_id(data["youtube_url"])
        except (KeyError, TypeError, ValueError, AttributeError):
            self.send_json(400, {"error": "Colle un lien valide vers une vidéo YouTube."})
            return
        try:
            response = requests.post(
                self.server.webhook,
                json={"youtube_url": f"https://www.youtube.com/watch?v={video_id}"},
                timeout=(3, 180),
            )
            if response.status_code == 404:
                self.send_json(503, {"error": "Publie le workflow Application web dans n8n."})
                return
            response.raise_for_status()
            result = response.json()
            if isinstance(result, list) and result:
                result = result[0]
            if isinstance(result, dict) and isinstance(result.get("error"), str):
                self.send_json(422, {"error": result["error"]})
            elif isinstance(result, dict) and isinstance(result.get("markdown"), str) and result["markdown"].strip():
                self.send_json(200, {"markdown": result["markdown"], "videoId": video_id})
            else:
                self.send_json(502, {"error": "n8n n’a pas renvoyé de fiche Markdown."})
        except requests.Timeout:
            self.send_json(504, {"error": "La génération a dépassé le délai. Réessaie."})
        except requests.RequestException:
            self.send_json(502, {"error": "La génération a échoué. Vérifie l’exécution dans n8n et la connexion Gemini."})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n8n-port", type=int, default=5678)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.webhook = f"http://127.0.0.1:{args.n8n_port}/webhook/youtube-to-notes-app"
        print(f"http://localhost:{args.port}", flush=True)
        server.serve_forever()
