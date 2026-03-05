# ViXTTS HTTP Service

Service HTTP chạy ViXTTS, dùng bởi `voice_service` khi `TTS_ENGINE=vixtts` và `TTS_VIXTTS_SERVICE_URL` được cấu hình. **Khuyến nghị** vì chạy tốt trên local (voice clone, offline).

**Chi tiết:** xem [USAGE.md](USAGE.md).

## Cài đặt và tải model

```powershell
cd vixtts_server
pip install -r requirements.txt
python download_model.py
```

Model lưu trong `vixtts_server/model` (repo Hugging Face `capleaf/viXTTS`).

**Lưu ý:** Gói TTS (Coqui) có thể xung đột với `transformers` 5.x (lỗi `BeamSearchScorer`). Nếu gặp lỗi, thử cài trong môi trường riêng: `pip install "transformers>=4.40,<4.46"` rồi mới `pip install TTS`, hoặc dùng venv tách cho ViXTTS.

## Chạy server

```powershell
cd vixtts_server
# Tuỳ chọn: set VIXTTS_REF_AUDIO tới file WAV mẫu giọng
# $env:VIXTTS_REF_AUDIO="e:\path\to\ref_vi.wav"
python -m uvicorn app:app --host 0.0.0.0 --port 5003
```

## Biến môi trường

| Biến | Mô tả | Mặc định |
|------|--------|-----------|
| `VIXTTS_MODEL_DIR` | Thư mục chứa model (config.json, model.pth, …) | `./model` |
| `VIXTTS_REF_AUDIO` | Đường dẫn WAV mẫu giọng (dùng khi client không gửi ref_audio) | (không bắt buộc nếu client luôn gửi ref_audio) |
| `VIXTTS_REPO_ID` | Repo Hugging Face model | `capleaf/viXTTS` |
| `VIXTTS_PORT` | Port HTTP | `5003` |

## API

- **GET /health** – Trả về 200 khi model đã load xong, 503 khi đang load hoặc lỗi.
- **POST /synthesize** – Form:
  - `text` (bắt buộc): text tiếng Việt.
  - `lang`: mã ngôn ngữ (mặc định `vi`).
  - `ref_audio`: file WAV mẫu giọng (optional).
  - `normalize_text`: true/false (mặc định true).
  - `use_deepfilter`: true/false (mặc định false).

  Response: body là file WAV (24kHz), `Content-Type: audio/wav`.
