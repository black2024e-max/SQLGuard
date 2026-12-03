from flask import Flask, render_template, request, jsonify
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
APP_LOCK = threading.Lock()
HISTORY = []
MAX_HISTORY = 30

# SQLGuard intentionally supports only the local DVWA training target.
DVWA_BASE = "http://127.0.0.1:8080"
DVWA_PATH = "/vulnerabilities/sqli/"
SQLMAP_TIMEOUT = 180
MAX_OUTPUT = 18000

def record(kind, status, summary, output=""):
    HISTORY.insert(0, {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "kind": kind, "status": status, "summary": summary,
        "output": output[-MAX_OUTPUT:]
    })
    del HISTORY[MAX_HISTORY:]

def validate_session(value):
    # PHP session IDs are typically alphanumeric; reject separators and shell syntax.
    return bool(re.fullmatch(r"[A-Za-z0-9,-]{8,128}", value or ""))

def sqlmap_path():
    return shutil.which("sqlmap")

def run_sqlmap(action, session_id):
    if not validate_session(session_id):
        return {"ok": False, "error": "Invalid PHPSESSID. Paste only the cookie value (8–128 letters, digits, comma or hyphen)."}
    binary = sqlmap_path()
    if not binary:
        return {"ok": False, "error": "SQLMap was not found. Install it with: sudo apt install sqlmap"}
    if not APP_LOCK.acquire(blocking=False):
        return {"ok": False, "error": "A scan is already running. Wait for it to finish."}

    target = DVWA_BASE + DVWA_PATH + "?id=1&Submit=Submit"
    cookie = f"PHPSESSID={session_id}; security=low"

    # Fixed, allow-listed commands. No user-provided URL, parameters, or shell execution.
    common = [
        binary, "-u", target, "--cookie", cookie, "--batch",
        "--random-agent", "--timeout=10", "--retries=1",
        "--technique=BEUSTQ", "--flush-session"
    ]
    commands = {
        "detect": common + ["--dbs"],
        "tables": common + ["-D", "dvwa", "--tables"],
        "columns": common + ["-D", "dvwa", "-T", "users", "--columns"]
    }
    if action not in commands:
        APP_LOCK.release()
        return {"ok": False, "error": "Unsupported action."}

    started = time.time()
    try:
        completed = subprocess.run(
            commands[action], capture_output=True, text=True,
            timeout=SQLMAP_TIMEOUT, check=False,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}
        )
        output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
        output = output[-MAX_OUTPUT:]
        ok = completed.returncode == 0
        summary = {
            "detect": "Database enumeration test finished.",
            "tables": "DVWA table enumeration finished.",
            "columns": "Users-table column inspection finished."
        }[action]
        status = "Completed" if ok else "Needs attention"
        record(action, status, summary, output)
        return {
            "ok": ok, "status": status, "summary": summary,
            "output": output or "(SQLMap returned no output.)",
            "duration": round(time.time() - started, 1),
            "returncode": completed.returncode
        }
    except subprocess.TimeoutExpired:
        msg = f"SQLMap exceeded the {SQLMAP_TIMEOUT}-second time limit and was stopped."
        record(action, "Timed out", msg, msg)
        return {"ok": False, "error": msg}
    except Exception as exc:
        msg = f"Could not run SQLMap: {type(exc).__name__}: {exc}"
        record(action, "Error", msg, msg)
        return {"ok": False, "error": msg}
    finally:
        APP_LOCK.release()

@app.get("/")
def index():
    return render_template("index.html", target=DVWA_BASE)

@app.get("/api/status")
def status():
    docker = shutil.which("docker")
    sqlmap = sqlmap_path()
    dvwa = False
    if docker:
        try:
            result = subprocess.run(
                [docker, "ps", "--filter", "name=dvwa", "--format", "{{.Names}}"],
                capture_output=True, text=True, timeout=5
            )
            dvwa = "dvwa" in result.stdout.splitlines()
        except Exception:
            pass
    return jsonify({
        "sqlmap_installed": bool(sqlmap),
        "docker_installed": bool(docker),
        "dvwa_container": dvwa,
        "target": DVWA_BASE
    })

@app.post("/api/scan")
def scan():
    data = request.get_json(silent=True) or {}
    action = data.get("action", "")
    session_id = (data.get("session_id") or "").strip()
    return jsonify(run_sqlmap(action, session_id))

@app.get("/api/history")
def history():
    return jsonify(HISTORY)

@app.get("/api/health")
def health():
    return jsonify({"app": "SQLGuard", "status": "running", "scope": "local DVWA only"})

if __name__ == "__main__":
    # Bind only to loopback: SQLGuard is a local lab tool, not a network service.
    app.run(host="127.0.0.1", port=5000, debug=False)
