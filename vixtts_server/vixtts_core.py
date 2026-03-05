# -*- coding: utf-8 -*-
"""
ViXTTS load + inference, không phụ thuộc Gradio.
Dùng bởi vixtts_server trong Engine-tts (mỗi engine một server, model trong ./model).
"""
import hashlib
import os
import string
import subprocess
import tempfile
from datetime import datetime

import torch
import torchaudio

# Tránh lỗi "TorchCodec is required" trên Windows: dùng soundfile backend
try:
    torchaudio.set_audio_backend("soundfile")
except Exception:
    pass

from huggingface_hub import hf_hub_download, snapshot_download
from underthesea import sent_tokenize
from unidecode import unidecode
try:
    from vinorm import TTSnorm
except ImportError:
    TTSnorm = None  # Trên Windows có thể không cài được vinorm

from TTS.tts.configs.xtts_config import XttsConfig
from TTS.tts.models.xtts import Xtts

XTTS_MODEL = None
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(SCRIPT_DIR, "model")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output")
FILTER_SUFFIX = "_DeepFilterNet3.wav"
os.makedirs(OUTPUT_DIR, exist_ok=True)

cache_queue = []
filter_cache = {}
conditioning_latents_cache = {}

# Gộp câu tối đa bao nhiêu ký tự trước khi gọi inference (giảm số lần gọi model)
MAX_CHARS_PER_CHUNK = 250


def clear_gpu_cache():
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def load_model(checkpoint_dir="model/", repo_id="capleaf/viXTTS", use_deepspeed=False):
    global XTTS_MODEL
    clear_gpu_cache()
    os.makedirs(checkpoint_dir, exist_ok=True)

    required_files = ["model.pth", "config.json", "vocab.json", "speakers_xtts.pth"]
    files_in_dir = os.listdir(checkpoint_dir)
    if not all(file in files_in_dir for file in required_files):
        yield f"Missing model files! Downloading from {repo_id}..."
        snapshot_download(
            repo_id=repo_id,
            repo_type="model",
            local_dir=checkpoint_dir,
        )
        hf_hub_download(
            repo_id="coqui/XTTS-v2",
            filename="speakers_xtts.pth",
            local_dir=checkpoint_dir,
        )
        yield f"Model download finished..."

    xtts_config = os.path.join(checkpoint_dir, "config.json")
    config = XttsConfig()
    config.load_json(xtts_config)
    XTTS_MODEL = Xtts.init_from_config(config)
    yield "Loading model..."
    XTTS_MODEL.load_checkpoint(
        config, checkpoint_dir=checkpoint_dir, use_deepspeed=use_deepspeed
    )
    if torch.cuda.is_available():
        XTTS_MODEL.cuda()
    if os.getenv("VIXTTS_USE_FP16", "").lower() in ("1", "true", "yes") and torch.cuda.is_available():
        try:
            XTTS_MODEL.half()
        except Exception:
            pass

    yield "Model Loaded!"


def warmup_default_ref(speaker_audio_path: str) -> None:
    """Tính sẵn conditioning latents cho ref mặc định để request đầu nhanh."""
    if not speaker_audio_path or not os.path.isfile(speaker_audio_path):
        return
    if XTTS_MODEL is None:
        return
    cache_key = (
        speaker_audio_path,
        XTTS_MODEL.config.gpt_cond_len,
        XTTS_MODEL.config.max_ref_len,
        XTTS_MODEL.config.sound_norm_refs,
    )
    if cache_key in conditioning_latents_cache:
        return
    if speaker_audio_path not in cache_queue:
        cache_queue.append(speaker_audio_path)
        invalidate_cache()
    gpt_cond_latent, speaker_embedding = XTTS_MODEL.get_conditioning_latents(
        audio_path=speaker_audio_path,
        gpt_cond_len=XTTS_MODEL.config.gpt_cond_len,
        max_ref_length=XTTS_MODEL.config.max_ref_len,
        sound_norm_refs=XTTS_MODEL.config.sound_norm_refs,
    )
    if next(XTTS_MODEL.parameters(), None) is not None and next(XTTS_MODEL.parameters()).dtype == torch.float16:
        gpt_cond_latent = gpt_cond_latent.half()
        speaker_embedding = speaker_embedding.half()
    conditioning_latents_cache[cache_key] = (gpt_cond_latent, speaker_embedding)


def invalidate_cache(cache_limit=50):
    if len(cache_queue) > cache_limit:
        key_to_remove = cache_queue.pop(0)
        if os.path.exists(key_to_remove):
            os.remove(key_to_remove)
        if os.path.exists(key_to_remove.replace(".wav", FILTER_SUFFIX)):
            os.remove(key_to_remove.replace(".wav", FILTER_SUFFIX))
        if key_to_remove in filter_cache:
            del filter_cache[key_to_remove]
        if key_to_remove in conditioning_latents_cache:
            del conditioning_latents_cache[key_to_remove]


def get_file_name(text, max_char=50):
    filename = text[:max_char]
    filename = filename.lower()
    filename = filename.replace(" ", "_")
    filename = filename.translate(
        str.maketrans("", "", string.punctuation.replace("_", ""))
    )
    filename = unidecode(filename)
    current_datetime = datetime.now().strftime("%m%d%H%M%S")
    filename = f"{current_datetime}_{filename}"
    return filename


def normalize_vietnamese_text(text):
    if TTSnorm is not None:
        try:
            text = TTSnorm(text, unknown=False, lower=False, rule=True)
        except (OSError, subprocess.CalledProcessError):
            pass
    text = (
        text.replace("..", ".")
        .replace("!.", "!")
        .replace("?.", "?")
        .replace(" .", ".")
        .replace(" ,", ",")
        .replace('"', "")
        .replace("'", "")
        .replace("AI", "Ây Ai")
        .replace("A.I", "Ây Ai")
    )
    return text


def calculate_keep_len(text, lang):
    if lang in ["ja", "zh-cn"]:
        return -1
    word_count = len(text.split())
    num_punct = text.count(".") + text.count("!") + text.count("?") + text.count(",")
    if word_count < 5:
        return 15000 * word_count + 2000 * num_punct
    elif word_count < 10:
        return 13000 * word_count + 2000 * num_punct
    return -1


def run_tts(lang, tts_text, speaker_audio_file, use_deepfilter, normalize_text, output_dir=None):
    """Returns (message, out_path). out_path is None on error."""
    global filter_cache, conditioning_latents_cache, cache_queue

    if XTTS_MODEL is None:
        return "You need to run the previous step to load the model !!", None

    if not speaker_audio_file:
        return "You need to provide reference audio!!!", None

    out_dir = output_dir or OUTPUT_DIR
    os.makedirs(out_dir, exist_ok=True)

    speaker_audio_key = speaker_audio_file
    if speaker_audio_key not in cache_queue:
        cache_queue.append(speaker_audio_key)
        invalidate_cache()

    if use_deepfilter and speaker_audio_key in filter_cache:
        speaker_audio_file = filter_cache[speaker_audio_key]
    elif use_deepfilter:
        try:
            subprocess.run(
                [
                    "deepFilter",
                    speaker_audio_file,
                    "-o",
                    os.path.dirname(speaker_audio_file),
                ],
                check=True,
                capture_output=True,
            )
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
        filtered_path = speaker_audio_file.replace(".wav", FILTER_SUFFIX)
        if os.path.exists(filtered_path):
            filter_cache[speaker_audio_key] = filtered_path
            speaker_audio_file = filtered_path
        else:
            filter_cache[speaker_audio_key] = speaker_audio_file

    cache_key = (
        speaker_audio_key,
        XTTS_MODEL.config.gpt_cond_len,
        XTTS_MODEL.config.max_ref_len,
        XTTS_MODEL.config.sound_norm_refs,
    )
    if cache_key in conditioning_latents_cache:
        gpt_cond_latent, speaker_embedding = conditioning_latents_cache[cache_key]
    else:
        gpt_cond_latent, speaker_embedding = XTTS_MODEL.get_conditioning_latents(
            audio_path=speaker_audio_file,
            gpt_cond_len=XTTS_MODEL.config.gpt_cond_len,
            max_ref_length=XTTS_MODEL.config.max_ref_len,
            sound_norm_refs=XTTS_MODEL.config.sound_norm_refs,
        )
        conditioning_latents_cache[cache_key] = (gpt_cond_latent, speaker_embedding)
    # FP16: đưa latent về half nếu model đang dùng half
    if XTTS_MODEL is not None and next(XTTS_MODEL.parameters(), None) is not None:
        if next(XTTS_MODEL.parameters()).dtype == torch.float16:
            gpt_cond_latent = gpt_cond_latent.half()
            speaker_embedding = speaker_embedding.half()

    if normalize_text and lang == "vi":
        tts_text = normalize_vietnamese_text(tts_text)

    if lang in ["ja", "zh-cn"]:
        sentences = [s for s in tts_text.split("。") if s.strip()]
    else:
        s = tts_text.strip()
        if len(s) < 120 and "." not in s and "!" not in s and "?" not in s:
            sentences = [s] if s else []
        else:
            sentences = [s for s in sent_tokenize(tts_text) if s.strip()]

    # Gộp câu thành chunk tối đa MAX_CHARS_PER_CHUNK → giảm số lần gọi inference
    chunks = []
    current = []
    current_len = 0
    for sent in sentences:
        need = len(sent) + (1 if current else 0)
        if current and current_len + need > MAX_CHARS_PER_CHUNK:
            chunks.append(" ".join(current))
            current = [sent]
            current_len = len(sent)
        else:
            current.append(sent)
            current_len += need
    if current:
        chunks.append(" ".join(current))

    waveforms = []
    sample_rates = []
    for chunk in chunks:
        out = XTTS_MODEL.inference(
            text=chunk,
            language=lang,
            gpt_cond_latent=gpt_cond_latent,
            speaker_embedding=speaker_embedding,
            temperature=XTTS_MODEL.config.temperature,
            length_penalty=XTTS_MODEL.config.length_penalty,
            repetition_penalty=XTTS_MODEL.config.repetition_penalty,
            top_k=XTTS_MODEL.config.top_k,
            top_p=XTTS_MODEL.config.top_p,
            enable_text_splitting=XTTS_MODEL.config.enable_text_splitting,
        )
        wav = out["wav"]
        sr = out["sample_rate"]
        waveforms.append(wav)
        sample_rates.append(sr)

    if not waveforms:
        return "No audio generated", None

    # Nối các waveform (cùng sample_rate)
    full_wav = torch.cat(waveforms, dim=-1)
    sr = sample_rates[0]

    filename = get_file_name(tts_text)
    out_path = os.path.join(out_dir, f"{filename}.wav")
    torchaudio.save(out_path, full_wav.unsqueeze(0), sr)
    return "Success", out_path

