"""DevTrack · 项目及技术更新进度追踪台 —— 零第三方 Web 框架本地服务器。

启动：python server.py
访问：http://127.0.0.1:8021
"""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from app import analytics, planner, store

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
MAX_BODY = 2 * 1024 * 1024


def health_payload() -> dict:
    state = store.load_state()
    return {
        "status": "ok",
        "today": analytics._today(),
        "streak": analytics.streak(),
        "projects": len(state["projects"]),
        "plans": len(state["plans"]),
        "logs": len(state["logs"]),
        "design_notes": len(state["design_notes"]),
        "tech_notes": len(state["tech_notes"]),
        "milestones": len(state["milestones"]),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def _send_json(self, payload, status: int = HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: str):
        if not os.path.isfile(path):
            self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
            return
        mime = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8",
            ".svg": "image/svg+xml",
            ".ico": "image/x-icon",
        }.get(os.path.splitext(path)[1], "application/octet-stream")
        with open(path, "rb") as fh:
            body = fh.read()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            raise ValueError("请求体为空或超过 2MB")
        data = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("请求体必须为 JSON 对象")
        return data

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        pid = qs.get("project_id", [None])[0]
        try:
            if path == "/api/health":
                return self._send_json(health_payload())
            if path == "/api/state":
                return self._send_json({
                    "state": store.load_state(),
                    "overview": analytics.overview(),
                })
            if path == "/api/overview":
                return self._send_json(analytics.overview())
            if path == "/api/activity":
                days = min(90, max(1, int(qs.get("days", ["14"])[0])))
                return self._send_json({"activity": analytics.activity(days, pid)})
            if path == "/api/report/daily":
                return self._send_json({"markdown": analytics.daily_report(qs.get("date", [None])[0], pid)})
            if path == "/api/report/weekly":
                return self._send_json({
                    "markdown": analytics.weekly_report(
                        qs.get("end", [None])[0], pid, min(30, max(2, int(qs.get("days", ["7"])[0])))
                    )
                })
            if path == "/api/report/digest":
                return self._send_json({"markdown": analytics.tech_digest(pid)})
            if path.startswith("/api/items/"):
                section = path.split("/")[3]
                filters = {k: qs[k][0] for k in ("date", "status", "category") if k in qs}
                return self._send_json({"items": store.list_items(section, pid, **filters)})
            if path in ("/", "/index.html"):
                return self._send_file(os.path.join(STATIC_DIR, "index.html"))
            if path.startswith("/static/"):
                rel = os.path.normpath(path[len("/static/"):]).lstrip("/\\")
                target = os.path.abspath(os.path.join(STATIC_DIR, rel))
                if target.startswith(os.path.abspath(STATIC_DIR) + os.sep):
                    return self._send_file(target)
                return self._send_json({"error": "forbidden"}, HTTPStatus.FORBIDDEN)
            return self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        except (ValueError, store.StoreError) as exc:
            return self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # noqa: BLE001
            return self._send_json({"error": f"服务异常：{exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            data = self._read_json()
            parts = path.strip("/").split("/")
            if len(parts) == 3 and parts[0] == "api" and parts[1] == "items":
                item = store.add_item(parts[2], {k: v for k, v in data.items() if k != "section"})
                return self._send_json({"item": item}, HTTPStatus.CREATED)
            if path == "/api/plan/generate":
                result = planner.generate_daily(
                    data.get("date"), data.get("project_id"), bool(data.get("carry_over", True))
                )
                return self._send_json(result)
            if path == "/api/plan/carry":
                return self._send_json(planner.roll_over_unfinished(data.get("date")))
            if path == "/api/import":
                state = store.replace_state(data.get("state", data))
                return self._send_json({"status": "ok", "projects": len(state["projects"])})
            return self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        except (ValueError, json.JSONDecodeError, store.StoreError) as exc:
            return self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # noqa: BLE001
            return self._send_json({"error": f"服务异常：{exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_PATCH(self):
        path = urlparse(self.path).path
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[0] != "api" or parts[1] != "items":
            return self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        try:
            patch = self._read_json()
            item = store.update_item(parts[2], parts[3], patch)
            return self._send_json({"item": item})
        except (ValueError, json.JSONDecodeError, store.StoreError) as exc:
            return self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def do_DELETE(self):
        path = urlparse(self.path).path
        parts = path.strip("/").split("/")
        if len(parts) != 4 or parts[0] != "api" or parts[1] != "items":
            return self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)
        try:
            ok = store.delete_item(parts[2], parts[3])
            if not ok:
                return self._send_json({"error": "记录不存在"}, HTTPStatus.NOT_FOUND)
            return self._send_json({"deleted": parts[3]})
        except store.StoreError as exc:
            return self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)


def main():
    port = int(os.environ.get("PORT", "8021"))
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"DevTrack 已启动：http://{host}:{port}")
    print("按 Ctrl+C 停止")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
