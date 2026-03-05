# -*- coding: utf-8 -*-
"""
Tải model ViXTTS vào thư mục ./model (trong vixtts_server).
Chạy từ thư mục vixtts_server: python download_model.py
"""
import os
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent
    model_dir = root / "model"
    model_dir.mkdir(parents=True, exist_ok=True)
    repo_id = os.getenv("VIXTTS_REPO_ID", "capleaf/viXTTS")

    from huggingface_hub import snapshot_download, hf_hub_download

    print(f"Download ViXTTS to {model_dir} from {repo_id}...")
    snapshot_download(
        repo_id=repo_id,
        repo_type="model",
        local_dir=str(model_dir),
    )
    print("Download speakers_xtts.pth from coqui/XTTS-v2...")
    hf_hub_download(
        repo_id="coqui/XTTS-v2",
        filename="speakers_xtts.pth",
        local_dir=str(model_dir),
    )
    print("Done. Model nằm tại:", model_dir)


if __name__ == "__main__":
    main()

