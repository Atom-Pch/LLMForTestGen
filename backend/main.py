import os
import sys
import threading
import requests
import uvicorn
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from llama_cpp import Llama
import chromadb

from db import create_db_and_tables
import dependency
from router import auth, chat, folder, profile

# --- CONFIGURATION & PATHS ---
APP_DIR = Path.home() / ".eztest"
MODELS_DIR = APP_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# REPLACE THESE WITH YOUR ACTUAL DIRECT DOWNLOAD LINKS
# For HuggingFace, ensure the URL contains '/resolve/main/'
MODEL_LINKS = {
    "test_case": {
        "file": "qwen3-4b-instruct-2507.Q8_0.gguf",
        "url": "https://huggingface.co/AtomP/NewQwenTestCase/resolve/main/qwen3-4b-instruct-2507.Q8_0.gguf",
    },
    "test_script": {
        "file": "Qwen2.5-Coder-7B-Instruct-Q8_0.gguf",
        "url": "https://huggingface.co/unsloth/Qwen2.5-Coder-7B-Instruct-128K-GGUF/resolve/main/Qwen2.5-Coder-7B-Instruct-Q8_0.gguf",
    },
    "embedding": {
        "file": "Qwen3-Embedding-4B-Q8_0.gguf",
        "url": "https://huggingface.co/Qwen/Qwen3-Embedding-4B-GGUF/resolve/main/Qwen3-Embedding-4B-Q8_0.gguf",
    },
}

# --- GLOBAL STATE FOR FRONTEND POLLING ---
startup_state = {
    "is_ready": False,
    "phase": "Connecting to backend...",
    "progress": 0,
    "detail": "",
}


def download_model_with_progress(url: str, dest: Path, model_name: str) -> str:
    """Downloads a file and updates the global dictionary for the frontend."""
    if dest.exists():
        return str(dest)

    startup_state["phase"] = f"Downloading {model_name}..."
    startup_state["progress"] = 0

    print(f"\nDownloading {dest.name} to {dest}...")
    response = requests.get(url, stream=True)
    response.raise_for_status()

    total_size = int(response.headers.get("content-length", 0))
    downloaded = 0

    with open(dest, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    # Update global state
                    startup_state["progress"] = int((downloaded / total_size) * 100)
                    startup_state["detail"] = (
                        f"{downloaded // (1024*1024)} MB / {total_size // (1024*1024)} MB"
                    )

    print(f"\nFinished downloading {dest.name}")
    return str(dest)


def background_initialization():
    """This runs in a separate thread so the API can start answering requests immediately."""
    try:
        startup_state["phase"] = "Initializing Database..."
        create_db_and_tables()

        # Download Models
        tc_path = download_model_with_progress(
            MODEL_LINKS["test_case"]["url"],
            MODELS_DIR / MODEL_LINKS["test_case"]["file"],
            "Test Case Model",
        )
        ts_path = download_model_with_progress(
            MODEL_LINKS["test_script"]["url"],
            MODELS_DIR / MODEL_LINKS["test_script"]["file"],
            "Test Script Model",
        )
        emb_path = download_model_with_progress(
            MODEL_LINKS["embedding"]["url"],
            MODELS_DIR / MODEL_LINKS["embedding"]["file"],
            "Embedding Model",
        )

        startup_state["phase"] = "Loading Models into RAM..."
        startup_state["progress"] = 100
        startup_state["detail"] = "This usually takes a few seconds"

        # Load LLMs
        dependency.test_case_llm = Llama(
            model_path=tc_path, n_ctx=8192, n_gpu_layers=-1, verbose=False
        )
        dependency.test_script_llm = Llama(
            model_path=ts_path, n_ctx=8192, n_gpu_layers=-1, verbose=False
        )
        dependency.embed_model = Llama(
            model_path=emb_path,
            n_ctx=4096,
            embedding=True,
            verbose=False,
            n_gpu_layers=-1,
        )

        # Load Vector DB
        startup_state["phase"] = "Connecting to Vector Database..."
        db_path = APP_DIR / "vector_database"
        client = chromadb.PersistentClient(path=str(db_path))
        dependency.chroma_collection = client.get_or_create_collection(
            "use_case_knowledge"
        )

        # DONE!
        startup_state["phase"] = "Ready"
        startup_state["detail"] = ""
        startup_state["is_ready"] = True
        print("1 System Ready!")

    except Exception as e:
        startup_state["phase"] = "Error during initialization"
        startup_state["detail"] = str(e)
        print(f"ERROR: {e}")


# --- LIFECYCLE MANAGER ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the heavy lifting in a background thread
    init_thread = threading.Thread(target=background_initialization, daemon=True)
    init_thread.start()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "app://-"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(folder.router, prefix="/api")
app.include_router(profile.router, prefix="/api")


# --- NEW STATUS ENDPOINT ---
@app.get("/api/setup-status")
def get_setup_status():
    return startup_state


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
