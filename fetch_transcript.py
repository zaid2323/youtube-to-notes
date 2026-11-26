"""Retrieve public YouTube captions from the CLI or a local HTTP service."""

import argparse
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import requests
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    CouldNotRetrieveTranscript,
    NoTranscriptFound,
    TranscriptsDisabled,
)


VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com",
                 "music.youtube.com", "www.youtube-nocookie.com"}


def extract_video_id(url: str) -> str:
    parts = urlsplit(url.strip())
    candidate = ""
    if parts.scheme in {"http", "https"} and parts.netloc.lower() == parts.hostname:
        if parts.hostname == "youtu.be":
            candidate = parts.path.removeprefix("/")
        elif parts.hostname in YOUTUBE_HOSTS:
            if parts.path == "/watch":
                values = parse_qs(parts.query, keep_blank_values=True).get("v", [])
                if len(values) == 1:
                    candidate = values[0]
            else:
                match = re.fullmatch(r"/(?:shorts|embed|live)/([A-Za-z0-9_-]{11})", parts.path)
                if match:
                    candidate = match.group(1)
    if not VIDEO_ID.fullmatch(candidate):
        raise ValueError("URL YouTube invalide.")
    return candidate


def fetch_transcript(video_id: str) -> str:
    if not VIDEO_ID.fullmatch(video_id):
        raise ValueError("Identifiant YouTube invalide.")
    with requests.Session() as session:
        request = session.request

        def request_with_timeout(*args, **kwargs):
            kwargs.setdefault("timeout", (5, 12))
            return request(*args, **kwargs)

        session.request = request_with_timeout
        tracks = YouTubeTranscriptApi(http_client=session).list(video_id)
        try:
            track = tracks.find_transcript(["fr", "en"])
        except NoTranscriptFound:
            track = next(iter(tracks), None)
            if track is None:
                raise
        return " ".join(" ".join(segment.text.split()) for segment in track.fetch()).strip()


def transcript_result(video_id: str) -> dict:
    try:
        return {"videoId": video_id, "transcript": fetch_transcript(video_id), "error": ""}
    except TranscriptsDisabled:
        error = "Les sous-titres de cette vidéo sont désactivés."
    except NoTranscriptFound:
        error = "Aucune piste de sous-titres trouvée."
    except CouldNotRetrieveTranscript:
        error = "YouTube ne permet pas de récupérer les sous-titres de cette vidéo."
    except requests.RequestException:
        error = "La connexion à YouTube a échoué. Réessaie dans quelques instants."
    except ValueError as exc:
        error = str(exc)
    return {"videoId": video_id, "transcript": "", "error": error}


class TranscriptHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path)
        if path.path == "/health":
            self.send_json(200, {"status": "ok"})
        elif path.path == "/transcript":
            video_id = parse_qs(path.query).get("video_id", [""])[0]
            self.send_json(200, transcript_result(video_id))
        else:
            self.send_json(404, {"error": "Route inconnue."})

    def send_json(self, status, payload):
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("url", nargs="?")
    mode.add_argument("--serve", action="store_true")
    args = parser.parse_args()
    if args.serve:
        with ThreadingHTTPServer(("127.0.0.1", 8765), TranscriptHandler) as server:
            print("Service de sous-titres sur http://127.0.0.1:8765", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
        return 0
    try:
        result = transcript_result(extract_video_id(args.url))
    except ValueError as exc:
        parser.error(str(exc))
    if result["error"]:
        print(result["error"], file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8")
    print(result["transcript"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
