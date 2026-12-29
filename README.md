# SureAI

SureAI is a local, open-source AI chat app that runs GGUF models on your own machine. It uses a FastAPI backend, a simple HTML/CSS/JS frontend, and `llama.cpp` (`llama-server`) for local model inference.

The goal is simple: download a model, start the app, and chat with it locally without sending your prompts to a cloud API.

## Features

- Local chat with GGUF models (via `llama.cpp`)
- Chat history stored locally in SQLite
- Multiple chat sessions (create/open/delete)
- Model selector in the UI
- Markdown rendering, code blocks, copy/download actions
- Voice input (browser speech recognition, when supported)
- Exact local date/time/day/month/year answers straight from the system clock (instant, no internet)
- Free, API-key-free web search (DuckDuckGo, Bing, Wikipedia, Open-Meteo weather) with `Auto / On / Off` toggle
- Light/dark theme
- One-click Windows launcher (`run.bat`)

## Project Structure

```text
.
├── backend/               # FastAPI app + model/inference/memory logic
│   ├── main.py
│   ├── inference.py
│   ├── model_manager.py
│   └── memory.py
├── frontend/              # Static web UI
│   ├── index.html
│   ├── app.js
│   └── style.css
├── database/              # SQLite DB (created locally)
├── models/                # Put your .gguf models here (not committed)
├── tools/llama.cpp/       # Put llama-server binaries here (not committed)
├── launcher.py            # Starts backend + frontend and opens browser
├── requirements.txt
├── run.bat
└── README.md
```

## Requirements

- **Windows 10/11** (current launcher/scripts are Windows-focused)
- **Python 3.10+** (Python 3.11 recommended)
- **llama.cpp Windows binaries** (includes `llama-server.exe`)
- At least one **GGUF model** file
- Enough RAM/CPU for the model you choose (smaller models run easier)

> Note: This project runs models locally. Performance depends on your CPU/RAM and the model size.

## Quick Start (Windows)

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
```

### 2. (Recommended) Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\activate
```

### 3. Install Python dependencies

```powershell
pip install -r requirements.txt
```

Or just run `run.bat` later — `launcher.py` will try to install missing packages automatically.

### 4. Download `llama.cpp` (Windows) and place files

1. Download a Windows release of `llama.cpp` (official releases page):
   - https://github.com/ggml-org/llama.cpp/releases
2. Extract it.
3. Copy the contents into this project folder:

```text
tools/llama.cpp/
```

Make sure this file exists:

```text
tools/llama.cpp/llama-server.exe
```

> Tip: Keep the DLL files from the llama.cpp release in the same folder as `llama-server.exe`.

### 5. Download a GGUF model

Download a `.gguf` model and place it in:

```text
models/
```

Examples (small models are easier to run):
- `Qwen/Qwen2.5-0.5B-Instruct-GGUF` (or similar small GGUF)
- `google/gemma-3-1b-it` GGUF quantized versions

You can download from Hugging Face manually and copy the `.gguf` file into `models/`.

### 6. Run the app

Double-click:

```text
run.bat
```

Or run from terminal:

```powershell
python launcher.py
```

The launcher will:
- start the backend on `http://127.0.0.1:8000`
- start the frontend on `http://127.0.0.1:5500`
- open the app in your browser

## How to Use

1. Open the app in browser (`http://127.0.0.1:5500`)
2. Select a model from the dropdown
3. Click **New chat** (or just send a message)
4. Start chatting

Your chats are saved locally in `database/chat.db`.

## Date, Time, Day & Year

Questions like "aaj ki date kya hai?", "kitne baje hue?", "kaun sa din hai?", or "what year is it?" are answered directly from your computer's system clock (`backend/system_info.py`). No web search, no guessing, instant answer. If you also ask for something live (e.g. "aaj ki date aur delhi ka mausam"), both the clock and web results are provided to the model.

## Free Web Search (No API Key)

The composer has a **Web** button that cycles through three modes (saved in your browser):

- **Auto** (default): searches the internet only when the question looks like it needs fresh or external facts (news, prices, "latest", "who is", weather, etc.).
- **On**: always searches the web before answering.
- **Off**: fully local, no internet requests.

Search uses free public sources with **no API key or paid plan**: DuckDuckGo Instant Answer API, Bing public results, Wikipedia API, and Open-Meteo for live weather. Top snippets are passed as context to your local GGUF model, and answer sources appear as clickable links under the reply. If you are offline, chat simply falls back to the local model.

You can also force a search by starting a message with `/search `, or test the endpoint directly:

```powershell
curl "http://127.0.0.1:8000/web-search?q=latest%20python%20version"
```

## Configuration Notes

- Backend API: `http://127.0.0.1:8000`
- Frontend: `http://127.0.0.1:5500`
- Local model server (`llama-server`): `http://127.0.0.1:8081`
- Default generation settings are in `backend/inference.py`
- Model loading settings are in `backend/model_manager.py`

## Troubleshooting

### "No models installed" in the dropdown
- Make sure your `.gguf` file is inside the `models/` folder.
- Restart the app after adding a model.

### `llama-server.exe` not found
- Confirm the file exists at `tools/llama.cpp/llama-server.exe`.
- If you extracted llama.cpp somewhere else, copy its binaries into `tools/llama.cpp/`.

### Port already in use (8000 / 5500 / 8081)
- Close the app already using that port.
- Then run `run.bat` again.

### Model loads slowly or fails
- Try a smaller GGUF model (lower quantization / fewer parameters).
- Close other heavy apps to free RAM.
- The first load can take time depending on model size.

### Voice input not working
- Voice input depends on browser support (Speech Recognition API).
- If unsupported, the app still works with text input.

## GitHub Upload / Open Source Setup (for maintainers)

This repo is prepared so you **do not upload large/local files**:

- `models/*.gguf` are ignored
- `tools/llama.cpp/*` binaries are ignored
- `database/*.db` is ignored
- `venv/` and caches are ignored

Before pushing to GitHub, make sure you do not commit your local model files or database.

## Contributing

Contributions are welcome.

1. Fork the repo
2. Create a branch (`git checkout -b feature/your-feature`)
3. Make your changes
4. Commit and push
5. Open a Pull Request

Please keep changes focused and include a short description of what you changed and why.

## Roadmap Ideas (Optional)

- Model download helper inside the UI
- Streaming responses
- Chat rename API/UI support
- Linux/macOS launcher support
- Better error messages in UI

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## Acknowledgements

- [llama.cpp](https://github.com/ggml-org/llama.cpp) for local inference runtime
- [FastAPI](https://fastapi.tiangolo.com/) for the backend API
- Open-source GGUF model creators and communities

## Upload This Project to GitHub

1. Create a new empty repository on GitHub (do not add README/license from GitHub if you already have them locally).

2. In this project folder, run:

```bash
git init
git add .
git commit -m "Initial commit: SureAI local chat app"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

If Git asks for authentication, use your GitHub username and a Personal Access Token (PAT) or GitHub CLI login.
