# VieNeu-TTS Server - Hướng dẫn sử dụng

Engine TTS tiếng Việt **khuyến nghị** vì chạy tốt trên local (on-device, offline).

## Cài đặt

```powershell
cd vieneu_server
pip install -r requirements.txt
python download_model.py
```

Model tải từ HuggingFace `pnnbao-ump/VieNeu-TTS` vào `./model`. Gói `vieneu` có thể tự tải khi chạy lần đầu.

**Khuyến nghị:** Cài [eSpeak-NG](https://github.com/espeak-ng/espeak-ng/releases) và thêm vào PATH để phát âm chính xác hơn.

## Chạy server

```powershell
cd vieneu_server
python -m uvicorn app:app --host 127.0.0.1 --port 5004
```

## Biến môi trường

| Biến | Mô tả | Mặc định |
|------|-------|----------|
| `VIENEU_MODEL_DIR` | Thư mục model | `./model` |
| `VIENEU_PORT` | Port | `5004` |

## API

### GET /health
Trả về `200 OK` khi model sẵn sàng.

### POST /synthesize
Form data:
- `text` (bắt buộc): text tiếng Việt (nên có dấu đầy đủ)

Response: WAV.

## Ví dụ gọi API

```powershell
# Health check
curl http://127.0.0.1:5004/health

# Synthesize
curl -X POST http://127.0.0.1:5004/synthesize -F "text=Xin chao, day la bai test." -o out.wav
```

## Lưu ý chất lượng

- Text **có dấu** (Xin chào, đây là) cho phát âm tốt hơn text không dấu.
- Model mặc định: 0.3B-Q4 GGUF (phù hợp CPU).

## Tích hợp voice_service

Đặt `TTS_ENGINE=vieneu` và `TTS_VIENEU_SERVICE_URL=http://127.0.0.1:5004`.
