
import os
import subprocess
import time
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODEL_DIR = os.path.join(BASE_DIR, "models")
LLAMA_SERVER = os.path.join(
    BASE_DIR,
    "tools",
    "llama.cpp",
    "llama-server.exe"
)

SERVER_URL = "http://127.0.0.1:8081"
SERVER_PROCESS = None
CURRENT_MODEL = None


def stop_model():
    global SERVER_PROCESS, CURRENT_MODEL

    if SERVER_PROCESS is not None:
        if SERVER_PROCESS.poll() is None:
            SERVER_PROCESS.terminate()

            try:
                SERVER_PROCESS.wait(timeout=10)
            except subprocess.TimeoutExpired:
                SERVER_PROCESS.kill()
                SERVER_PROCESS.wait()

        SERVER_PROCESS = None

    CURRENT_MODEL = None


def switch_model(model_id: str):
    global SERVER_PROCESS, CURRENT_MODEL

    model_path = os.path.join(MODEL_DIR, model_id)

    if not os.path.isfile(model_path):
        raise ValueError("Selected model does not exist.")

    if not model_id.lower().endswith(".gguf"):
        raise ValueError("Invalid model file.")

    if not os.path.isfile(LLAMA_SERVER):
        raise FileNotFoundError("llama-server.exe not found.")

    if CURRENT_MODEL == model_id and SERVER_PROCESS is not None:
        if SERVER_PROCESS.poll() is None:
            return True

    stop_model()

    command = [
        LLAMA_SERVER,
        "-m", model_path,
        "--host", "127.0.0.1",
        "--port", "8081",
        "-c", "2048",
        "-t", "4"
    ]

    SERVER_PROCESS = subprocess.Popen(
        command,
        cwd=BASE_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
    )

    for _ in range(60):
        if SERVER_PROCESS.poll() is not None:
            raise RuntimeError("AI model server failed to start.")

        try:
            response = requests.get(
                f"{SERVER_URL}/health",
                timeout=2
            )

            if response.ok:
                CURRENT_MODEL = model_id
                return True

        except requests.RequestException:
            pass

        time.sleep(1)

    stop_model()
    raise TimeoutError("AI model loading timed out.")
