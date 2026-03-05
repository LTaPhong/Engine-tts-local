# -*- coding: utf-8 -*-
"""
Tải model VieNeu-TTS vào thư mục ./model (trong vieneu_server).
Chạy từ thư mục vieneu_server: python download_model.py

Gói vieneu tự tải từ HuggingFace khi khởi tạo Vieneu() lần đầu.
Script này tải repo về local để lưu trữ trong thư mục engine (optional).
"""
import os
from pathlib import Path

def main():
    root = Path(__file__).resolve().parent
    model_dir = root / "model"
    model_dir.mkdir(parents=True, exist_ok=True)
    repo_id = os.getenv("VIENEU_REPO_ID", "pnnbao-ump/VieNeu-TTS")

    from huggingface_hub import snapshot_download

    print(f"Download VieNeu-TTS to {model_dir} from {repo_id}...")
    snapshot_download(
        repo_id=repo_id,
        repo_type="model",
        local_dir=str(model_dir),
    )
    print("Done. Model nằm tại:", model_dir)
    print("Lưu ý: gói 'vieneu' có thể vẫn dùng cache HF. Để dùng thư mục này, set env trước khi chạy server (nếu thư viện hỗ trợ).")


if __name__ == "__main__":
    main()
