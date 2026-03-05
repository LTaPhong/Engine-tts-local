# -*- coding: utf-8 -*-
"""
Test ViXTTS HTTP service va voice_service (engine=vixtts).
Chay: python test_vixtts_service.py
"""
import os
import sys
import time

# Service URL (trung voi VIXTTS_PORT trong vixtts_server)
SERVICE_URL = os.getenv("TTS_VIXTTS_SERVICE_URL", "http://127.0.0.1:5003")


def test_health():
    """GET /health - doi model load xong (co the mat 30s-2ph)."""
    try:
        import httpx
    except ImportError:
        print("pip install httpx")
        return False
    print(f"Checking {SERVICE_URL}/health ...")
    for i in range(60):
        try:
            r = httpx.get(f"{SERVICE_URL}/health", timeout=5)
            if r.status_code == 200:
                print("  [OK] ViXTTS service ready")
                return True
            print(f"  [{r.status_code}] {r.text[:80]}")
        except Exception as e:
            print(f"  Attempt {i+1}: {e}")
        time.sleep(5)
    print("  [FAIL] Timeout waiting for model")
    return False


def test_synthesize():
    """POST /synthesize - tra ve WAV."""
    try:
        import httpx
    except ImportError:
        return False
    text = "Thảo luận câu hỏi tiếp theo lương 5x -7x.."
    print(f"POST /synthesize (text length={len(text)}) ...")
    try:
        t0 = time.perf_counter()
        try:
            r = httpx.post(
                f"{SERVICE_URL}/synthesize",
                data={"text": text, "lang": "vi", "normalize_text": True},
                timeout=120,
            )
        finally:
            elapsed = time.perf_counter() - t0
        r.raise_for_status()
        out_path = "output/vixtts_test_out.wav"
        os.makedirs("output", exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(r.content)
        print(f"  [OK] Saved to {out_path} ({len(r.content)} bytes)")
        print(f"  [TIME] /synthesize: {elapsed:.2f}s ({elapsed*1000:.0f} ms)")
        return True
    except Exception as e:
        print(f"  [ERR] {e}")
        print(f"  [TIME] /synthesize: {elapsed:.2f}s")
        return False


def test_voice_service_integration():
    """Goi voice_service.synthesize voi engine=vixtts (can TTS_VIXTTS_SERVICE_URL)."""
    os.environ["TTS_VIXTTS_SERVICE_URL"] = SERVICE_URL
    os.environ["TTS_ENGINE"] = "vixtts"
    try:
        from voice_service import text_to_speech_service
        import asyncio
    except ImportError as e:
        print(f"[SKIP] voice_service: {e}")
        return None
    async def run():
        return await text_to_speech_service.synthesize(
            text="Xin chào, test từ voice_service với engine ViXTTS.",
            engine="vixtts",
        )
    try:
        result = asyncio.run(run())
        print("  [OK] voice_service.synthesize(engine=vixtts):", result.get("audio_url"))
        return True
    except Exception as e:
        print("  [ERR]", e)
        return False


if __name__ == "__main__":
    print("=== 1. Health ===\n")
    if not test_health():
        sys.exit(1)
    print("\n=== 2. Synthesize (direct) ===\n")
    test_synthesize()
    # Bước 3 bỏ qua: cần env đầy đủ (edge_tts, dotenv, ...). Chỉ test service trực tiếp.
    print("\nDone.")
