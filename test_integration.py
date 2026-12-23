"""End-to-end CLI test with a local stand-in for the Ollama chat endpoint."""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Chat(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        candidates = json.loads(body["messages"][1]["content"])["notes"]
        key, text = next(iter(candidates.items()))
        reply = json.dumps({"id": key, "quote": text})
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"message": {"content": reply}}).encode())

    def log_message(self, *args):
        pass


class Pipeline(unittest.TestCase):
    def test_review_and_decision(self):
        try:
            server = HTTPServer(("127.0.0.1", 11434), Chat)
        except OSError:
            self.skipTest("Local Ollama port unavailable")
        with server, tempfile.TemporaryDirectory() as folder:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def run(*args):
                subprocess.run([sys.executable, ROOT / "agent.py", *args], check=True,
                               cwd=folder, capture_output=True, timeout=15)

            try:
                run("assess", ROOT / "demo.json", "--model", "stub")
                report = json.loads((Path(folder) / "review.json").read_text())
                self.assertIn("/notes/0", report["rows"][1]["context"])
                self.assertEqual(report["rows"][1]["state"], "Exception")
                run("decide", "review.json", "return", "--reviewer", "R22",
                    "--reason", "Investigate delay")
                html = (Path(folder) / "review.html").read_text(encoding="utf8")
                self.assertIn("Investigate delay", html)
            finally:
                server.shutdown()
                thread.join()
