"""Launch the interactive CSC decision demonstration from a source checkout."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import threading
from urllib.parse import urlsplit

from . import faculty_demo as runtime
from experiments import faculty_demo as external

MAX_REQUEST_BYTES = 4096
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/console.css": ("console.css", "text/css; charset=utf-8"),
          "/console.js": ("console.js", "text/javascript; charset=utf-8")}


def external_configuration():
    """Return only the frozen external target; never expose credentials."""
    spec = external.load_spec()
    return {"context": spec["cluster"]["context"], "image": spec["image"]}


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def execute_external(server, run_id):
    """Run the existing bounded external workflow and retain its returned evidence."""
    def progress(stage, details):
        with server.run_lock:
            record = server.runs[run_id]
            record["stage"] = stage
            record["details"] = details
            record.setdefault("timeline", []).append({"at": datetime.now(timezone.utc).isoformat(),
                                                       "stage": stage, "details": details})
            if details.get("kubernetes_run_id"):
                record["kubernetes_run_id"] = details["kubernetes_run_id"]
    try:
        config = external_configuration()
        output = external.cloud_run("live", config["context"], config["image"], run_id, progress=progress)
        prepared = read_json(output / "prepared.json")
        comparison = read_json(output / "comparison.json")
        with server.run_lock:
            server.runs[run_id] = {"schema_version": 1, "status": "COMPLETE", "run_id": run_id,
                                   "prepared": prepared, "comparison": comparison,
                                   "executed_at": datetime.now(timezone.utc).isoformat(),
                                   "environment": {"context": config["context"],
                                                   "result_directory": str(output),
                                                   "mode": "external-kubernetes"}}
    except Exception as error:
        with server.run_lock:
            server.runs[run_id] = {"schema_version": 1, "status": "ERROR", "run_id": run_id,
                                   "error": f"{type(error).__name__}: {error}"}


def kubernetes_activity(record):
    """Read live Job/Pod state only; this endpoint never mutates the cluster."""
    run_id = record.get("kubernetes_run_id")
    if not run_id:
        return {"jobs": [], "pods": []}
    try:
        jobs = external.kube_items("jobs", run_id, external_configuration()["context"])
        pods = external.kube_items("pods", run_id, external_configuration()["context"])
        return {"jobs": [{"name": job["metadata"]["name"], "status": job.get("status", {})} for job in jobs],
                "pods": [external.pod_record(pod) for pod in pods]}
    except (OSError, RuntimeError, ValueError, json.JSONDecodeError) as error:
        return {"jobs": [], "pods": [], "error": str(error)}


def handler(console_dir):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_json(self, status, value):
            body = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/healthz":
                return self.send_json(200, {"status": "ok"})
            if path == "/api/environment":
                try:
                    return self.send_json(200, {"status": "READY", **external_configuration(),
                                                "mode": "external-kubernetes"})
                except (OSError, ValueError) as error:
                    return self.send_json(503, {"status": "ERROR", "error": str(error)})
            if path.startswith("/api/runs/"):
                run_id = path.removeprefix("/api/runs/")
                with self.server.run_lock:
                    record = self.server.runs.get(run_id)
                    response = None if record is None else dict(record)
                if response is not None and response.get("status") == "RUNNING":
                    response["kubernetes"] = kubernetes_activity(response)
                return self.send_json(404 if response is None else 200,
                                      {"status": "NOT_FOUND"} if response is None else response)
            if path not in STATIC:
                return self.send_json(404, {"status": "NOT_FOUND"})
            name, content_type = STATIC[path]
            body = (console_dir / name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if urlsplit(self.path).path != "/api/runs":
                return self.send_json(405, {"status": "READ_ONLY"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 2 <= size <= MAX_REQUEST_BYTES:
                    raise ValueError("request size outside budget")
                payload = json.loads(self.rfile.read(size))
                if set(payload) != {"run_id"}:
                    raise ValueError("request must contain only run_id")
                runtime._experiment_id(payload["run_id"])
                with self.server.run_lock:
                    if payload["run_id"] in self.server.runs:
                        raise ValueError("run id already exists")
                    self.server.runs[payload["run_id"]] = {"status": "RUNNING", "run_id": payload["run_id"],
                                                            "stage": "QUEUED", "timeline": []}
                threading.Thread(target=execute_external, args=(self.server, payload["run_id"]), daemon=True).start()
            except (TypeError, ValueError, json.JSONDecodeError) as error:
                return self.send_json(400, {"status": "ERROR", "error": str(error)})
            except (PermissionError, RuntimeError) as error:
                return self.send_json(503, {"status": "ERROR", "error": str(error)})
            return self.send_json(202, {"status": "RUNNING", "run_id": payload["run_id"]})
    return Handler


def main():
    root = Path(__file__).resolve().parents[1]
    server = ThreadingHTTPServer(("127.0.0.1", 8080), handler(root / "deployments" / "faculty-console"))
    server.daemon_threads = True
    server.run_lock = threading.Lock()
    server.runs = {}
    print("CSC Decision Studio: http://127.0.0.1:8080")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
