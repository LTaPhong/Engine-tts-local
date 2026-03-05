# -*- coding: utf-8 -*-
"""
VITS Vietnamese (MMS-TTS) HTTP service. Model lưu trong ./model (tải bằng download_model.py).

Env:
  VITS_MODEL_DIR: thư mục model (mặc định ./model, chứa facebook/mms-tts-vie)
  VITS_PORT: port (mặc định 5005)
"""
import os
import tempfile
import threading
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Form
from fastapi.responses import Response, PlainTextResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vits_server")

app = FastAPI(title="VITS Vietnamese TTS Service", version="0.1.0")

_root = Path(__file__).resolve().parent
_model_dir = os.getenv("VITS_MODEL_DIR", str(_root / "model"))

_model_ready = False
_model_error: str | None = None
_model = None
_tokenizer = None


def _load_model_worker():
    global _model_ready, _model_error, _model, _tokenizer
    try:
        from transformers import VitsModel, AutoTokenizer
        import torch
        # Load từ thư mục local (sau khi chạy download_model.py)
        if not os.path.isdir(_model_dir):
            raise FileNotFoundError(f"Thư mục model không tồn tại: {_model_dir}. Chạy: python download_model.py")
        _tokenizer = AutoTokenizer.from_pretrained(_model_dir)
        _model = VitsModel.from_pretrained(_model_dir)
        if torch.cuda.is_available():
            _model = _model.cuda()
        _model_ready = True
        logger.info("VITS Vietnamese model loaded")
    except Exception as e:
        _model_error = str(e)
        logger.exception("VITS load failed")


@app.on_event("startup")
def startup():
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
    if not _model_ready or _model is None or _tokenizer is None:
        if _model_error:
            raise HTTPException(status_code=503, detail=f"Model error: {_model_error}")
        raise HTTPException(status_code=503, detail="Model still loading")

    import asyncio
    import torch
    import numpy as np

    def _run():
        inputs = _tokenizer(text, return_tensors="pt")
        device = next(_model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with torch.no_grad():
            out = _model(**inputs)
        waveform = out.waveform.cpu().numpy().squeeze()
        sr = _model.config.sampling_rate
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            try:
                import soundfile as sf
                sf.write(path, waveform, sr)
            except ImportError:
                import scipy.io.wavfile as wavio
                wavio.write(path, sr, (waveform * 32767).astype(np.int16))
            with open(path, "rb") as f:
                return f.read()
        finally:
            if os.path.exists(path):
                os.remove(path)

    wav_bytes = await asyncio.to_thread(_run)

    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=vits_out.wav"},
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("VITS_PORT", "5005"))
    uvicorn.run(app, host="0.0.0.0", port=port)
