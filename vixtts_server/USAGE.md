# ViXTTS Server - Hướng dẫn sử dụng

Engine TTS tiếng Việt **khuyến nghị** vì chạy tốt trên local (voice clone, offline).

## Cài đặt

```powershell
cd vixtts_server
pip install -r requirements.txt
python download_model.py
```

Model tải: `capleaf/viXTTS` + `speakers_xtts.pth` vào `./model`.

**Lưu ý:** Nếu gặp lỗi `BeamSearchScorer` (xung đột transformers 5.x), chạy trước:
```powershell
pip install "transformers>=4.40,<4.46"
pip install TTS
```

## Chạy server

```powershell
cd vixtts_server

# Bắt buộc: file WAV mẫu giọng (hoặc client gửi ref_audio mỗi request)
$env:VIXTTS_REF_AUDIO = "e:\path\to\ref_vi.wav"

python -m uvicorn app:app --host 127.0.0.1 --port 5003
```

## Biến môi trường

| Biến | Mô tả | Mặc định |
|------|-------|----------|
| `VIXTTS_MODEL_DIR` | Thư mục model | `./model` |
| `VIXTTS_REF_AUDIO` | WAV mẫu giọng (khi client không gửi) | (bắt buộc) |
| `VIXTTS_REPO_ID` | Repo Hugging Face | `capleaf/viXTTS` |
| `VIXTTS_PORT` | Port | `5003` |

## API

### GET /health
Trả về `200 OK` khi model đã load xong.

### POST /synthesize
Form data:
- `text` (bắt buộc): text tiếng Việt
- `lang`: `vi` (mac dinh)
- `ref_audio`: file WAV mau giong (optional)
- `normalize_text`: true/false
- `use_deepfilter`: true/false

Response: WAV 24kHz.

## Ví dụ gọi API

```powershell
# Health check
curl http://127.0.0.1:5003/health

# Synthesize (cần ref_audio hoặc VIXTTS_REF_AUDIO)
curl -X POST http://127.0.0.1:5003/synthesize -F "text=Xin chào" -F "lang=vi" -o out.wav
```

## Tích hợp voice_service

Đặt `TTS_ENGINE=vixtts` và `TTS_VIXTTS_SERVICE_URL=http://127.0.0.1:5003`.
