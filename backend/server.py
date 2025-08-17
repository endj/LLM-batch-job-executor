import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

from llm_task_queue import TaskQueue

queue = TaskQueue()


def dataclass_to_dict(obj):
    if isinstance(obj, list):
        return [dataclass_to_dict(o) for o in obj]
    if hasattr(obj, "__dataclass_fields__"):
        d = asdict(obj)
        for k, v in d.items():
            d[k] = dataclass_to_dict(v)
        return d
    return obj


class RequestHandler(BaseHTTPRequestHandler):
    def _set_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json_response(self, status_code, data):
        self.send_response(status_code)
        self._set_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed_url = urlparse(self.path)
        query_params = parse_qs(parsed_url.query)

        if parsed_url.path == "/query_tasks":
            task_name = query_params.get("task", [None])[0]
            task_names = task_name.split(",") if task_name else None

            try:
                tasks = queue.query_tasks_by_name(task_names) if task_names else queue.query_all_tasks()
                tasks_dict = dataclass_to_dict(tasks)
                self._send_json_response(200, tasks_dict)
            except Exception as e:
                self._send_json_response(500, {"error": str(e)})

        elif parsed_url.path == "/archive_task":
            task_name = query_params.get("task_name", [None])[0]
            if not task_name:
                self._send_json_response(400, {"error": "task_name parameter is required"})
                return

            try:
                queue.archieve_task(task_name)
                self._send_json_response(200, {"status": "archived", "task_name": task_name})
            except Exception as e:
                self._send_json_response(500, {"error": str(e)})

        else:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), RequestHandler)
    print("Server running on http://0.0.0.0:8000")
    server.serve_forever()
