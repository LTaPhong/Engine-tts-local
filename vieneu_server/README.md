# VieNeu-TTS HTTP Service

Chạy VieNeu-TTS dưới dạng server HTTP. `voice_service` gọi khi `TTS_ENGINE=vieneu` và `TTS_VIENEU_SERVICE_URL` được set. **Khuyến nghị** vì chạy tốt trên local (on-device, offline).

**Chi tiết:** xem [USAGE.md](USAGE.md).

## Cài đặt và tải model

```powershell
cd vieneu_server
pip install -r requirements.txt
python download_model.py
```

Model lưu trong `vieneu_server/model` (repo HuggingFace pnnbao-ump/VieNeu-TTS). Gói `vieneu` có thể vẫn dùng cache HF khi chạy lần đầu.

## Chạy server

```powershell
cd vieneu_server
python -m uvicorn app:app --host 0.0.0.0 --port 5004
```

Env: `VIENEU_MODEL_DIR` (mặc định `./model`), `VIENEU_PORT` (mặc định 5004).

## API

- **GET /health** – 200 khi model sẵn sàng.
- **POST /synthesize** – Form `text` (bắt buộc). Trả về WAV.
