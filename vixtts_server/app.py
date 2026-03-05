# -*- coding: utf-8 -*-
"""
ViXTTS HTTP service (Option B).
Chạy trực tiếp trong thư mục vixtts_server (model trong ./model).

Env:
  VIXTTS_MODEL_DIR: thư mục model (mặc định ./model)
  VIXTTS_REF_AUDIO: WAV mặc định làm reference (bắt buộc nếu client không gửi ref_audio)
  VIXTTS_REPO_ID: repo Hugging Face (mặc định capleaf/viXTTS)
  VIXTTS_PORT: port (mặc định 5003)
"""
import os
import tempfile
import threading
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import Response, PlainTextResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vixtts_server")

app = FastAPI(title="ViXTTS TTS Service", version="0.1.0")

_root = Path(__file__).resolve().parent
_model_dir = os.getenv("VIXTTS_MODEL_DIR", str(_root / "model"))
_default_ref_audio = os.getenv("VIXTTS_REF_AUDIO", "")
_repo_id = os.getenv("VIXTTS_REPO_ID", "capleaf/viXTTS")

_model_ready = False
_model_error: str | None = None
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="vixtts")


def _load_model_worker():
    global _model_ready, _model_error
    try:
        from vixtts_core import load_model, warmup_default_ref
        for _ in load_model(checkpoint_dir=_model_dir, repo_id=_repo_id, use_deepspeed=False):
            pass
        _model_ready = True
        logger.info("ViXTTS model loaded")
        if _default_ref_audio and os.path.isfile(_default_ref_audio):
            try:
                warmup_default_ref(_default_ref_audio)
                logger.info("Default ref latents warmed up")
            except Exception as e:
                logger.warning("Warmup default ref failed: %s", e)
    except Exception as e:
        _model_error = str(e)
        logger.exception("ViXTTS load failed")


@app.on_event("startup")
def startup():
    os.makedirs(_model_dir, exist_ok=True)
    t = threading.Thread(target=_load_model_worker, daemon=True)
    t.start()


@app.get("/health", response_class=PlainTextResponse)
def health():
    """Service sẵn sàng khi model đã load xong."""
    if _model_ready:
        return "ok"
    if _model_error:
        raise HTTPException(status_code=503, detail=f"Model load failed: {_model_error}")
    raise HTTPException(status_code=503, detail="Model loading...")


@app.post("/synthesize")
async def synthesize(
    text: str = Form(..., description="Text tiếng Việt cần tổng hợp"),
    lang: str = Form("vi"),
    ref_audio: UploadFile | None = File(None),
    normalize_text: bool = Form(True),
    use_deepfilter: bool = Form(False),
):
    """
    Tổng hợp giọng nói từ text. Trả về WAV (24kHz).
    ref_audio: file WAV mẫu giọng (optional); nếu không gửi thì dùng VIXTTS_REF_AUDIO.
    """
    if not _model_ready:
        if _model_error:
            raise HTTPException(status_code=503, detail=f"Model error: {_model_error}")
        raise HTTPException(status_code=503, detail="Model still loading")

    try:
        from vixtts_core import run_tts
    except ImportError as e:
        raise HTTPException(status_code=503, detail=f"vixtts_core not available: {e}")

    ref_path = _default_ref_audio
    if ref_audio and ref_audio.filename:
        suffix = Path(ref_audio.filename).suffix or ".wav"
        fd, ref_path = tempfile.mkstemp(suffix=suffix)
        os.close(fd)
        try:
            content = await ref_audio.read()
            with open(ref_path, "wb") as f:
                f.write(content)
        except Exception:
            if os.path.exists(ref_path):
                os.remove(ref_path)
            raise HTTPException(status_code=400, detail="Invalid ref_audio file")

    if not ref_path or not os.path.isfile(ref_path):
        if ref_audio:
            raise HTTPException(status_code=400, detail="ref_audio file invalid or missing")
        raise HTTPException(
            status_code=400,
            detail="No reference audio. Set VIXTTS_REF_AUDIO or send ref_audio form file.",
        )

    import asyncio
    try:
        msg, out_path = await asyncio.get_running_loop().run_in_executor(
            _executor,
            lambda: run_tts(
                lang=lang,
                tts_text=text,
                speaker_audio_file=ref_path,
                use_deepfilter=use_deepfilter,
                normalize_text=normalize_text,
            ),
        )
    except Exception as e:
        logger.exception("run_tts failed")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if ref_audio and ref_audio.filename and ref_path != _default_ref_audio and os.path.exists(ref_path):
            try:
                os.remove(ref_path)
            except Exception:
                pass

    if not out_path or not os.path.isfile(out_path):
        raise HTTPException(status_code=500, detail="No output file produced")

    try:
        with open(out_path, "rb") as f:
            wav_bytes = f.read()
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass

    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={"Content-Disposition": "attachment; filename=vixtts_out.wav"},
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("VIXTTS_PORT", "5003"))
    uvicorn.run(app, host="0.0.0.0", port=port)
