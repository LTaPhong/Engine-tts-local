# -*- coding: utf-8 -*-
"""
Test 3 engine TTS qua HTTP service: ViXTTS, VieNeu-TTS, VITS.
Set env TTS_VIXTTS_SERVICE_URL, TTS_VIENEU_SERVICE_URL, TTS_VITS_SERVICE_URL (vd. http://localhost:5003).
Chạy: python test_tts_engines.py (trong env đã activate)
"""
import os
import sys
import io
from pathlib import Path

try:
    import httpx
except ImportError:
    print("pip install httpx")
    sys.exit(1)

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

OUTPUT_DIR = Path(__file__).resolve().parent / "output"
SAMPLE_TEXT = "Xin chào, đây là bài test tổng hợp giọng nói tiếng Việt từ các engine khác nhau."


def ensure_output_dir():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Output: {OUTPUT_DIR}")


def test_service(
    name: str,
    base_url: str,
    out_filename: str,
) -> bool:
    """Gọi GET /health rồi POST /synthesize (text), lưu WAV ra output."""
    base_url = (base_url or "").rstrip("/")
    if not base_url:
        print(f"  [SKIP] {name}: chưa set URL (vd. TTS_VIXTTS_SERVICE_URL=http://localhost:5003)")
        return False
    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.get(f"{base_url}/health")
            if r.status_code != 200:
                print(f"  [ERR] {name} health: {r.status_code}")
                return False
            data: dict = {"text": SAMPLE_TEXT}
            r2 = client.post(
                f"{base_url}/synthesize",
                data=data,
                timeout=120.0,
            )
            r2.raise_for_status()
            out_path = OUTPUT_DIR / out_filename
            out_path.write_bytes(r2.content)
            print(f"  [OK] {name} -> {out_path.name}")
            return True
    except Exception as e:
        print(f"  [ERR] {name}: {e}")
        return False


def main():
    ensure_output_dir()
    all_results = []

    print("--- ViXTTS ---")
    url_vixtts = os.getenv("TTS_VIXTTS_SERVICE_URL", "")
    if test_service("ViXTTS", url_vixtts, "vixtts_test_out.wav"):
        all_results.append(("ViXTTS", str(OUTPUT_DIR / "vixtts_test_out.wav")))

    print("--- VieNeu-TTS ---")
    url_vieneu = os.getenv("TTS_VIENEU_SERVICE_URL", "")
    if test_service("VieNeu-TTS", url_vieneu, "vieneu_tts_vi.wav"):
        all_results.append(("VieNeu-TTS", str(OUTPUT_DIR / "vieneu_tts_vi.wav")))

    print("--- VITS Vietnamese ---")
    url_vits = os.getenv("TTS_VITS_SERVICE_URL", "")
    if test_service("VITS Vietnamese", url_vits, "vits_tts_vi.wav"):
        all_results.append(("VITS Vietnamese", str(OUTPUT_DIR / "vits_tts_vi.wav")))

    summary_path = OUTPUT_DIR / "results.txt"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("Engine TTS tiếng Việt - Kết quả test (3 engine qua HTTP)\n")
        f.write("Sample: " + SAMPLE_TEXT + "\n\n")
        for name, path in all_results:
            f.write(f"{name}\t{path}\n")
    print(f"Tóm tắt: {summary_path}")
    print("--- Xong. Kiểm tra thư mục output. ---")


if __name__ == "__main__":
    main()
