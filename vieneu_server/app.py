# -*- coding: utf-8 -*-
"""
VieNeu-TTS HTTP service. Chạy độc lập, model lưu trong ./model (tải bằng download_model.py).

Env:
  VIENEU_MODEL_DIR: thư mục model (mặc định ./model)
  VIENEU_PORT: port (mặc định 5004)
"""
import os
import tempfile
import threading
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Form
from fastapi.responses import Response, PlainTextResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vieneu_server")

app = FastAPI(title="VieNeu-TTS Service", version="0.1.0")

_root = Path(__file__).resolve().parent
_model_dir = os.getenv("VIENEU_MODEL_DIR", str(_root / "model"))

_model_ready = False
_model_error: str | None = None
_tts = None


def _load_model_worker():
    global _model_ready, _model_error, _tts
    try:
        from vieneu import Vieneu
        # Nếu có thư mục model local (đã tải), vieneu có thể dùng qua env hoặc mặc định cache
        os.makedirs(_model_dir, exist_ok=True)
        _tts = Vieneu()
        _model_ready = True
        logger.info("VieNeu-TTS model loaded")
    except Exception as e:
        _model_error = str(e)
        logger.exception("VieNeu load failed")


@app.on_event("startup")
def startup():
    os.makedirs(_model_dir, exist_ok=True)
    t = threading.Thread(target=_load_model_worker, daemon=True)
    t.start()


@app.get("/health", response_class=PlainTextResponse)
def health():
    if _model_ready:
        return "ok"
    if _model_error:
        raise HTTPException(status_code=503, detail=f"Model load failed: {_model_error}")
    raise HTTPException(status_code=503, detail="Model loading...")


@app.post("/synthesize")
async def synthesize(
    text: str = Form(..., description="Text tiếng Việt cần tổng hợp"),
):
    if not _model_ready or _tts is None:
        if _model_error:
            raise HTTPException(status_code=503, detail=f"Model error: {_model_error}")
        raise HTTPException(status_code=503, detail="Model still loading")

    try:
        fd, out_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            audio = _tts.infer(text=text)
            _tts.save(audio, out_path)
            with open(out_path, "rb") as f:
                wav_bytes = f.read()
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)
    except Exception as e:
        logger.exception("synthesize failed")
        raise HTTPException(status_code=500, detail=str(e))

    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=vieneu_out.wav"},
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("VIENEU_PORT", "5004"))
    uvicorn.run(app, host="0.0.0.0", port=port)
