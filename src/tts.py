
"""Offline Persian text-to-speech using Piper."""

import io
import re
import wave
from functools import lru_cache
from pathlib import Path

from piper import PiperVoice, SynthesisConfig


MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "fa_IR-amir-medium.onnx"
)


def clean_text(text: str) -> str:
    """Prepare Persian text for speech synthesis."""

    text = re.sub(
        r"\[([^\]]+)\]\([^)]+\)",
        r"\1",
        text
    )
    text = re.sub(r"[*#`_]", "", text)

    return " ".join(text.split())


@lru_cache(maxsize=1)
def load_tts_model():
    """Load the offline voice once."""

    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Piper voice model not found: {MODEL_PATH}"
        )

    config_path = Path(str(MODEL_PATH) + ".json")

    if not config_path.is_file():
        raise FileNotFoundError(
            f"Piper voice configuration not found: {config_path}"
        )

    return PiperVoice.load(str(MODEL_PATH))


def text_to_speech(
    text: str,
    voice: str = "male",
    rate: str = "+0%"
) -> bytes:
    """
    Return generated WAV audio as bytes.

    voice: retained for compatibility with app.py.
    rate: Edge-style speed, e.g. '-20%', '+0%', '+20%'.
    """

    text = clean_text(text)

    if not text:
        raise ValueError("متن برای تبدیل به صدا خالی است.")

    # Current installed model is a male Persian voice.
    if voice not in {"male", "مرد"}:
        raise ValueError(
            "فعلاً فقط مدل صدای مرد نصب شده است."
        )

    speed_percent = int(rate.replace("%", ""))

    speed_factor = 1 + speed_percent / 100

    if speed_factor <= 0:
        raise ValueError("سرعت گفتار نامعتبر است.")

    model = load_tts_model()

    settings = SynthesisConfig(
        length_scale=1.0 / speed_factor
    )

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as wav_file:
        model.synthesize_wav(
            text,
            wav_file,
            syn_config=settings
        )

    return buffer.getvalue()
