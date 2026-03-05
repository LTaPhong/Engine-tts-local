# Kế hoạch tích hợp TTS tiếng Việt (3 engine local)

## 1. Tổng quan

Dự án Engine-TTS gồm **3 engine TTS tiếng Việt** chạy **local** (offline), mỗi engine một server HTTP riêng. Các engine được **khuyến nghị** vì chạy tốt trên máy local, không phụ thuộc API bên ngoài.

| Engine | Port | Model | Đặc điểm |
|--------|------|-------|----------|
| **ViXTTS** | 5003 | capleaf/viXTTS | Voice clone, cần ref WAV |
| **VieNeu-TTS** | 5004 | pnnbao-ump/VieNeu-TTS | On-device, 0.3B-Q4 GGUF |
| **VITS Vietnamese** | 5005 | facebook/mms-tts-vie | MMS-TTS, transformers |

## 2. Kiến trúc

- **Mỗi engine = 1 server FastAPI** độc lập (GET /health, POST /synthesize).
- **Model** tải và lưu trong thư mục của từng server (`vixtts_server/model`, `vieneu_server/model`, `vits_server/model`).
- **Client** (vd. voice_service) gọi TTS qua HTTP khi cần.

## 3. Tích hợp voice_service

- Đặt `TTS_ENGINE`: `vixtts` | `vieneu` | `vits`.
- Đặt URL tương ứng: `TTS_VIXTTS_SERVICE_URL`, `TTS_VIENEU_SERVICE_URL`, `TTS_VITS_SERVICE_URL`.
- voice_service gọi HTTP tới server được chọn.

## 4. Checklist triển khai (đã hoàn thành)

- [x] ViXTTS: `vixtts_server/` – app.py, vixtts_core.py, download_model.py
- [x] VieNeu-TTS: `vieneu_server/` – app.py, download_model.py
- [x] VITS: `vits_server/` – app.py, download_model.py
- [x] Test: test_vixtts_service.py, test_vieneu_service.py, test_vits_service.py, test_tts_engines.py
- [x] Docs: README.md, USAGE.md từng server

## 5. Lưu ý

- **ViXTTS:** Cần `VIXTTS_REF_AUDIO` (WAV mẫu). TTS (Coqui) có thể xung đột transformers 5.x → dùng `transformers>=4.40,<4.46` nếu gặp lỗi BeamSearchScorer.
- **VieNeu:** Nên cài eSpeak-NG; text có dấu cho chất lượng tốt hơn.
- **VITS:** Model nhẹ, chạy ổn trên CPU.
