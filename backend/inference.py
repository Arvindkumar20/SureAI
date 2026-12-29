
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
When a current local date/time is provided, answer date, time, day, month or year questions directly from it without guessing. When web search results are provided, use them to answer current or factual questions and cite sources like [1], [2]. If they do not contain the answer, say so instead of guessing.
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


def generate_response(messages: list, model_id: str, context: str | None = None) -> str:

    available_models = get_available_models()

    if not any(model["id"] == model_id for model in available_models):
        raise ValueError("Selected AI model is not installed.")

    # Load selected model
    switch_model(model_id)

    # Keep a single system message: templates like Gemma 3 require strictly
    # alternating user/assistant roles after the system prompt.
    system_content = SYSTEM_PROMPT.strip()
    if context:
        system_content = f"{system_content}\n\n{context.strip()}"

    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_content},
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

    if not response.ok:
        raise RuntimeError(
            f"Local model server error {response.status_code}: {response.text[:500]}"
        )

    data = response.json()

    return data["choices"][0]["message"]["content"].strip()
