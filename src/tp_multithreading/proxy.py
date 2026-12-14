#!/usr/bin/env python3
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from queue import Empty

from tp_multithreading.manager import PORT, QueueClient
from tp_multithreading.task import Task


class Proxy(BaseHTTPRequestHandler):
    def respond(self, status: int, content: str) -> None:
        body = content.encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            task = self.server.client.task_queue.get(timeout=1)
        except Empty:
            self.respond(204, "")  # File momentanément vide, pas une fin de lot.
            return
        self.respond(200, "null" if task is None else task.to_json())

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                raise ValueError("Corps vide")
            task = Task.from_json(self.rfile.read(length).decode())
            self.server.client.result_queue.put(task)
        except (ValueError, KeyError, TypeError) as exc:
            self.respond(400, json.dumps({"error": str(exc)}))
            return
        self.respond(200, json.dumps({"status": "ok"}))


def make_server(port: int = 8000, manager_port: int = PORT) -> ThreadingHTTPServer:
    client = QueueClient(port=manager_port)
    server = ThreadingHTTPServer(("127.0.0.1", port), Proxy)
    server.client = client
    return server


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with make_server(args.port) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
