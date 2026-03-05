# Engine TTS tiếng Việt

Ba engine TTS chạy **mỗi engine một server** riêng, model tải và lưu trong thư mục của từng engine. Các engine này được **khuyến nghị** vì chạy tốt trên máy local (offline), không phụ thuộc API bên ngoài.

## 3 engine

| Engine | Port | Thư mục model | Ghi chú |
|--------|------|---------------|---------|
| **ViXTTS** | 5003 | `vixtts_server/model` | Voice clone, cần ref WAV |
| **VieNeu-TTS** | 5004 | `vieneu_server/model` | On-device, eSpeak-NG khuyến nghị |
| **VITS Vietnamese** | 5005 | `vits_server/model` | facebook/mms-tts-vie (MMS-TTS) |

## Cấu trúc dự án

```
Engine-tts/
├── .venv/                 # Virtualenv chung (tạo: python -m venv .venv)
├── requirements.txt       # Dependencies chung (httpx, fastapi, uvicorn)
├── voice_service.py      # Gọi TTS qua HTTP
├── vixtts_server/        # Server ViXTTS
│   ├── requirements.txt
│   ├── USAGE.md          # Hướng dẫn chi tiết
│   ├── download_model.py
│   └── app.py
├── vieneu_server/
│   ├── requirements.txt
│   ├── USAGE.md
│   ├── download_model.py
│   └── app.py
├── vits_server/
│   ├── requirements.txt
│   ├── USAGE.md
│   ├── download_model.py
│   └── app.py
├── test_vixtts_service.py
├── test_vieneu_service.py
├── test_vits_service.py
├── test_tts_engines.py   # Test cả 3 qua HTTP
└── output/               # File WAV kết quả test
```

## Cài đặt nhanh

```powershell
# 1. Tạo venv
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Cài dependencies chung
pip install -r requirements.txt

# 3. Cài từng server (theo thứ tự)
pip install -r vixtts_server/requirements.txt
pip install -r vieneu_server/requirements.txt
pip install -r vits_server/requirements.txt
```

## Tải model (mỗi engine)

| Engine | Lệnh |
|--------|------|
| ViXTTS | `cd vixtts_server` → `python download_model.py` |
| VieNeu | `cd vieneu_server` → `python download_model.py` |
| VITS | `cd vits_server` → `python download_model.py` |

Chi tiết: xem `vixtts_server/USAGE.md`, `vieneu_server/USAGE.md`, `vits_server/USAGE.md`.

## Chạy từng server

| Engine | Lệnh |
|--------|------|
| ViXTTS | `cd vixtts_server` → `python -m uvicorn app:app --host 127.0.0.1 --port 5003` |
| VieNeu | `cd vieneu_server` → `python -m uvicorn app:app --host 127.0.0.1 --port 5004` |
| VITS | `cd vits_server` → `python -m uvicorn app:app --host 127.0.0.1 --port 5005` |

**Lưu ý ViXTTS:** Cần set `VIXTTS_REF_AUDIO` trỏ tới file WAV mẫu giọng (hoặc client gửi ref_audio mỗi request).

## Test

```powershell
# Test từng engine
$env:TTS_VIXTTS_SERVICE_URL = "http://127.0.0.1:5003"
python test_vixtts_service.py

$env:TTS_VIENEU_SERVICE_URL = "http://127.0.0.1:5004"
python test_vieneu_service.py

$env:TTS_VITS_SERVICE_URL = "http://127.0.0.1:5005"
python test_vits_service.py

# Test cả 3
$env:TTS_VIXTTS_SERVICE_URL = "http://127.0.0.1:5003"
$env:TTS_VIENEU_SERVICE_URL = "http://127.0.0.1:5004"
$env:TTS_VITS_SERVICE_URL   = "http://127.0.0.1:5005"
python test_tts_engines.py
```

Kết quả: `output/*.wav`, `output/results.txt`.

## Tích hợp voice_service

Đặt biến môi trường:

- `TTS_ENGINE`: `vixtts` | `vieneu` | `vits`
- `TTS_VIXTTS_SERVICE_URL`, `TTS_VIENEU_SERVICE_URL`, `TTS_VITS_SERVICE_URL` (tương ứng)

Ví dụ: `TTS_ENGINE=vieneu` và `TTS_VIENEU_SERVICE_URL=http://127.0.0.1:5004`.
