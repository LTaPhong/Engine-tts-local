# VITS Vietnamese Server - Hướng dẫn sử dụng

Engine TTS tiếng Việt **khuyến nghị** vì chạy tốt trên local (nhẹ, offline).

## Cài đặt

```powershell
cd vits_server
pip install -r requirements.txt
python download_model.py
```

Model tải: `facebook/mms-tts-vie` (MMS-TTS) vào `./model`.

## Chạy server

```powershell
cd vits_server
python -m uvicorn app:app --host 127.0.0.1 --port 5005
```

## Biến môi trường

| Biến | Mô tả | Mặc định |
|------|-------|----------|
| `VITS_MODEL_DIR` | Thư mục model | `./model` |
| `VITS_PORT` | Port | `5005` |

## API

### GET /health
Trả về `200 OK` khi model sẵn sàng.

### POST /synthesize
Form data:
- `text` (bắt buộc): text tiếng Việt

Response: WAV.

## Ví dụ gọi API

```powershell
# Health check
curl http://127.0.0.1:5005/health

# Synthesize
curl -X POST http://127.0.0.1:5005/synthesize -F "text=Xin chao, day la bai test VITS." -o out.wav
```

## Tích hợp voice_service

Đặt `TTS_ENGINE=vits` và `TTS_VITS_SERVICE_URL=http://127.0.0.1:5005`.
