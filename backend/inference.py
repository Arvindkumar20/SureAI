
import os
import requests

from backend.model_manager import switch_model

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE_DIR, "models")

LLAMA_SERVER_URL = "http://127.0.0.1:8081/v1/chat/completions"

SYSTEM_PROMPT = """
You are SureAI, an intelligent and helpful AI assistant.
Give clear, accurate and useful answers.
Explain technical topics in simple language when needed.
"""


def get_available_models():
    if not os.path.exists(MODEL_DIR):
        return []

    return [
        {
            "id": filename,
            "name": os.path.splitext(filename)[0].replace("-", " ").upper()
        }
        for filename in sorted(os.listdir(MODEL_DIR))
        if filename.lower().endswith(".gguf")
    ]


def generate_response(messages: list, model_id: str) -> str:

    available_models = get_available_models()

    if not any(model["id"] == model_id for model in available_models):
        raise ValueError("Selected AI model is not installed.")

    # Load selected model
    switch_model(model_id)

    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            *messages
        ],
        "temperature": 0.7,
        "max_tokens": 50000,
        "stream": False
    }

    response = requests.post(
        LLAMA_SERVER_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()

    data = response.json()

    return data["choices"][0]["message"]["content"].strip()
