# -*- coding: utf-8 -*-
"""
Test VieNeu-TTS HTTP service va voice_service (engine=vieneu).
Chay: python test_vieneu_service.py
"""
import os
import sys
import time

SERVICE_URL = os.getenv("TTS_VIENEU_SERVICE_URL", "http://127.0.0.1:5004")


def test_health():
    """GET /health - doi model load xong."""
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
                print("  [OK] VieNeu-TTS service ready")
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
    text = "Khác biệt chủ yếu do text đầu vào (có/không dấu và độ dài), không phải do model hay voice khác nhau. Để giọng ổn định và tự nhiên, nên dùng text có dấu tiếng Việt đầy đủ."
    print(f"POST /synthesize (text length={len(text)}) ...")
    try:
        t0 = time.perf_counter()
        r = httpx.post(
            f"{SERVICE_URL}/synthesize",
            data={"text": text},
            timeout=120,
        )
        elapsed = time.perf_counter() - t0
        r.raise_for_status()
        out_path = "output/vieneu_test_out.wav"
        os.makedirs("output", exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(r.content)
        print(f"  [OK] Saved to {out_path} ({len(r.content)} bytes)")
        print(f"  [TIME] /synthesize: {elapsed:.2f}s ({elapsed*1000:.0f} ms)")
        return True
    except Exception as e:
        print(f"  [ERR] {e}")
        return False


def test_voice_service_integration():
    """Goi voice_service.synthesize voi engine=vieneu."""
    os.environ["TTS_VIENEU_SERVICE_URL"] = SERVICE_URL
    os.environ["TTS_ENGINE"] = "vieneu"
    try:
        from voice_service import text_to_speech_service
        import asyncio
    except ImportError as e:
        print(f"[SKIP] voice_service: {e}")
        return None
    async def run():
        return await text_to_speech_service.synthesize(
            text="Xin chao, test tu voice_service voi engine VieNeu.",
            engine="vieneu",
        )
    try:
        result = asyncio.run(run())
        print("  [OK] voice_service.synthesize(engine=vieneu):", result.get("audio_url"))
        return True
    except Exception as e:
        print("  [ERR]", e)
        return False


if __name__ == "__main__":
    print("=== 1. Health ===\n")
    if not test_health():
        sys.exit(1)
    print("\n=== 2. Synthesize (direct) ===\n")
    if not test_synthesize():
        sys.exit(1)
    print("\n=== 3. voice_service (optional) ===\n")
    test_voice_service_integration()
    print("\nDone.")
