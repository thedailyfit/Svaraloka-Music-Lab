"""
Audio I/O utilities for loading, saving, and inspecting audio files.
"""

import os
import numpy as np
from typing import Optional, Tuple, Dict, Any

try:
    import soundfile as sf
except ImportError:
    sf = None

try:
    import librosa
except ImportError:
    librosa = None


def load_audio(
    file_path: str,
    sr: int = 22050,
    mono: bool = True,
) -> Tuple[np.ndarray, int]:
    """
    Load an audio file and return (audio_data, sample_rate).

    Args:
        file_path: Path to the audio file.
        sr: Target sample rate (default 22050).
        mono: Convert to mono if True.

    Returns:
        Tuple of (audio numpy array, sample rate).
    """
    if librosa is not None:
        y, sr_out = librosa.load(file_path, sr=sr, mono=mono)
        return y, sr_out
    elif sf is not None:
        y, sr_out = sf.read(file_path, dtype="float32")
        if mono and y.ndim > 1:
            y = np.mean(y, axis=1)
        return y, sr_out
    else:
        raise ImportError("Install librosa or soundfile to load audio files.")


def save_audio(
    file_path: str,
    audio_data: np.ndarray,
    sr: int = 22050,
    format: str = "wav",
) -> str:
    """
    Save audio data to a file.

    Args:
        file_path: Output file path.
        audio_data: Audio numpy array.
        sr: Sample rate.
        format: Output format (wav, flac, ogg).

    Returns:
        Absolute path to saved file.
    """
    os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)

    if sf is not None:
        sf.write(file_path, audio_data, sr, format=format)
    else:
        # Fallback: write raw WAV using scipy
        from scipy.io import wavfile
        # Convert float to int16
        if audio_data.dtype == np.float32 or audio_data.dtype == np.float64:
            audio_data = (audio_data * 32767).astype(np.int16)
        wavfile.write(file_path, sr, audio_data)

    return os.path.abspath(file_path)


def get_audio_info(file_path: str) -> Dict[str, Any]:
    """
    Get basic audio file information.

    Returns:
        Dictionary with keys: duration, sample_rate, channels, frames, format.
    """
    if sf is not None:
        info = sf.info(file_path)
        return {
            "duration": info.duration,
            "sample_rate": info.samplerate,
            "channels": info.channels,
            "frames": info.frames,
            "format": info.format,
            "file_path": file_path,
        }
    elif librosa is not None:
        duration = librosa.get_duration(path=file_path)
        y, sr = librosa.load(file_path, sr=None, mono=False)
        channels = 1 if y.ndim == 1 else y.shape[0]
        return {
            "duration": duration,
            "sample_rate": sr,
            "channels": channels,
            "frames": len(y) if y.ndim == 1 else y.shape[1],
            "format": os.path.splitext(file_path)[1].lstrip("."),
            "file_path": file_path,
        }
    else:
        raise ImportError("Install librosa or soundfile to inspect audio files.")
