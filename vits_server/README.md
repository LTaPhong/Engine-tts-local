# VITS Vietnamese (MMS-TTS) HTTP Service

Chạy VITS tiếng Việt (facebook/mms-tts-vie) dưới dạng server HTTP. `voice_service` gọi khi `TTS_ENGINE=vits` và `TTS_VITS_SERVICE_URL` được set. **Khuyến nghị** vì chạy tốt trên local (nhẹ, offline).

**Chi tiết:** xem [USAGE.md](USAGE.md).

## Cài đặt và tải model

```powershell
cd vits_server
pip install -r requirements.txt
python download_model.py
```

Model lưu trong `vits_server/model`.

## Chạy server

```powershell
cd vits_server
python -m uvicorn app:app --host 0.0.0.0 --port 5005
```

Env: `VITS_MODEL_DIR` (mặc định `./model`), `VITS_PORT` (mặc định 5005).

## API

- **GET /health** – 200 khi model sẵn sàng.
- **POST /synthesize** – Form `text` (bắt buộc). Trả về WAV.
