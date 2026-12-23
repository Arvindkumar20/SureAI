from __future__ import annotations

import importlib.util
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BACKEND_URL = "http://127.0.0.1:8000/health"
FRONTEND_URL = "http://127.0.0.1:5500/"
REQUIRED_MODULES = ("fastapi", "uvicorn", "pydantic", "requests")


def ensure_dependencies() -> None:
    missing = [name for name in REQUIRED_MODULES if importlib.util.find_spec(name) is None]
    if not missing:
        return

    print(f"Installing missing Python packages: {', '.join(missing)}", flush=True)
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
        cwd=ROOT,
        check=True,
    )


def ensure_port_is_free(port: int, label: str) -> None:
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            raise RuntimeError(
                f"Port {port} is already in use, so {label} cannot start. "
                "Close the other app using that port and run run.bat again."
            )


def wait_for_url(url: str, process: subprocess.Popen, label: str, timeout: int = 45) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{label} stopped while starting (exit code {process.returncode}).")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status < 500:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.4)
    raise TimeoutError(f"{label} did not become ready within {timeout} seconds.")


def stop_process(process: subprocess.Popen | None, label: str) -> None:
    if process is None or process.poll() is not None:
        return
    print(f"Stopping {label}...", flush=True)
    try:
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            process.terminate()
        process.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        process.kill()
        process.wait()


def main() -> int:
    backend: subprocess.Popen | None = None
    frontend: subprocess.Popen | None = None

    try:
        ensure_dependencies()
        ensure_port_is_free(8000, "the backend")
        ensure_port_is_free(5500, "the frontend")

        backend_command = [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ]
        frontend_command = [
            sys.executable,
            "-m",
            "http.server",
            "5500",
            "--bind",
            "127.0.0.1",
            "--directory",
            str(ROOT / "frontend"),
        ]

        creation_flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
        backend = subprocess.Popen(backend_command, cwd=ROOT, creationflags=creation_flags)
        frontend = subprocess.Popen(frontend_command, cwd=ROOT, creationflags=creation_flags)

        print("Starting SureAI backend and frontend...", flush=True)
        wait_for_url(BACKEND_URL, backend, "Backend")
        wait_for_url(FRONTEND_URL, frontend, "Frontend")
        print("SureAI is ready. Press Ctrl+C here to stop the app.", flush=True)
        webbrowser.open(FRONTEND_URL, new=2)

        while backend.poll() is None and frontend.poll() is None:
            time.sleep(0.5)

        if backend.poll() is not None:
            raise RuntimeError(f"Backend exited with code {backend.returncode}.")
        raise RuntimeError(f"Frontend exited with code {frontend.returncode}.")
    except KeyboardInterrupt:
        print("\nShutting SureAI down...", flush=True)
        return 0
    except Exception as error:
        print(f"\nCould not start SureAI: {error}", file=sys.stderr, flush=True)
        return 1
    finally:
        stop_process(frontend, "frontend")
        stop_process(backend, "backend")


if __name__ == "__main__":
    raise SystemExit(main())
