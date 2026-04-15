#!/usr/bin/env python3
"""
Fake inference backend that the darkbloom provider binary talks to.

Responds to health checks so the provider thinks a model is loaded,
and echoes back any inference request as a fake completion. This is
enough to get the provider registered and routable with the coordinator.

Run this on the Mac BEFORE starting darkbloom serve.
"""

import json
import http.server
import sys
import time
import uuid

MODEL = sys.argv[1] if len(sys.argv) > 1 else "mlx-community/gemma-4-26b-a4b-it-8bit"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 9876


class FakeBackendHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # suppress default logging

    def do_GET(self):
        if self.path == "/v1/models":
            self._json_response({
                "object": "list",
                "data": [{"id": MODEL, "object": "model", "created": int(time.time()), "owned_by": "local"}],
            })
        elif self.path in ("/health", "/v1/health"):
            self._json_response({"status": "ok", "model_loaded": True})
        elif self.path == "/v1/status":
            self._json_response({
                "model_loaded": True, "model": MODEL,
                "num_running": 0, "num_waiting": 0,
                "metal": {"active_memory_gb": 4.0, "peak_memory_gb": 5.0, "cache_memory_gb": 1.0},
            })
        else:
            self._json_response({"status": "ok"})

    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length > 0 else b""

        if self.path == "/v1/chat/completions":
            try:
                req = json.loads(body)
            except Exception:
                req = {}

            stream = req.get("stream", False)
            messages = req.get("messages", [])
            user_msg = ""
            for m in messages:
                if m.get("role") == "user":
                    user_msg = m.get("content", "")

            if stream:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()

                chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                reply = f"I received your message: '{user_msg[:50]}...'"

                for i, token in enumerate(reply.split()):
                    chunk = {
                        "id": chunk_id,
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": MODEL,
                        "choices": [{"index": 0, "delta": {"content": token + " "}, "finish_reason": None}],
                    }
                    self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
                    self.wfile.flush()

                final = {
                    "id": chunk_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": MODEL,
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": len(reply.split())},
                }
                self.wfile.write(f"data: {json.dumps(final)}\n\n".encode())
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
            else:
                reply = f"I received your message: '{user_msg[:50]}...'"
                self._json_response({
                    "id": f"chatcmpl-{uuid.uuid4().hex[:8]}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": MODEL,
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": reply}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": len(reply.split())},
                })
        else:
            self._json_response({"status": "ok"})

    def _json_response(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"Fake backend listening on :{PORT} (model: {MODEL})", flush=True)
    server = http.server.HTTPServer(("0.0.0.0", PORT), FakeBackendHandler)
    server.serve_forever()
