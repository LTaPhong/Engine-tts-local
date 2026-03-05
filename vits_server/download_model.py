# -*- coding: utf-8 -*-
"""
Tải model VITS Vietnamese (facebook/mms-tts-vie) vào thư mục ./model (trong vits_server).
Chạy từ thư mục vits_server: python download_model.py
"""
import os
from pathlib import Path

def main():
    root = Path(__file__).resolve().parent
    model_dir = root / "model"
    model_dir.mkdir(parents=True, exist_ok=True)
    repo_id = os.getenv("VITS_MODEL_ID", "facebook/mms-tts-vie")

    from huggingface_hub import snapshot_download

    print(f"Download VITS Vietnamese to {model_dir} from {repo_id}...")
    snapshot_download(
        repo_id=repo_id,
        repo_type="model",
        local_dir=str(model_dir),
    )
    print("Done. Model at:", model_dir)


if __name__ == "__main__":
    main()
