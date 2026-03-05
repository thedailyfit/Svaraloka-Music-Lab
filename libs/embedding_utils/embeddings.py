"""
Audio embedding generation using CLAP, AudioCLIP, or MFCC fallback.
"""

import numpy as np
from typing import Optional, List

try:
    import librosa
except ImportError:
    librosa = None

# Embedding dimension constants
MFCC_EMBEDDING_DIM = 128
CLAP_EMBEDDING_DIM = 512


def generate_embedding(
    audio_data: np.ndarray,
    sr: int = 22050,
    method: str = "mfcc",
    model=None,
) -> np.ndarray:
    """
    Generate an embedding vector from audio data.

    Args:
        audio_data: Audio numpy array (mono).
        sr: Sample rate.
        method: Embedding method - 'clap', 'audioclip', or 'mfcc'.
        model: Pre-loaded model instance (for CLAP/AudioCLIP).

    Returns:
        Embedding vector as numpy array.
    """
    if method == "clap" and model is not None:
        return _generate_clap_embedding(audio_data, sr, model)
    elif method == "audioclip" and model is not None:
        return _generate_audioclip_embedding(audio_data, sr, model)
    else:
        return generate_mfcc_embedding(audio_data, sr)


def generate_mfcc_embedding(
    audio_data: np.ndarray,
    sr: int = 22050,
    n_mfcc: int = 13,
    target_dim: int = MFCC_EMBEDDING_DIM,
) -> np.ndarray:
    """
    Generate MFCC-based embedding (fallback when CLAP unavailable).

    Creates a fixed-length embedding by computing statistical moments
    of MFCC features across time frames.

    Args:
        audio_data: Audio numpy array.
        sr: Sample rate.
        n_mfcc: Number of MFCC coefficients.
        target_dim: Target embedding dimension.

    Returns:
        Normalized embedding vector of shape (target_dim,).
    """
    if librosa is not None:
        mfccs = librosa.feature.mfcc(y=audio_data, sr=sr, n_mfcc=n_mfcc)
        delta = librosa.feature.delta(mfccs)
        delta2 = librosa.feature.delta(mfccs, order=2)

        # Compute statistics across time
        features = []
        for feat in [mfccs, delta, delta2]:
            features.extend([
                np.mean(feat, axis=1),
                np.std(feat, axis=1),
                np.min(feat, axis=1),
                np.max(feat, axis=1),
            ])

        embedding = np.concatenate(features)
    else:
        # Pure numpy fallback using FFT
        n_fft = min(2048, len(audio_data))
        n_frames = max(1, len(audio_data) // (n_fft // 2))

        frame_features = []
        for i in range(min(n_frames, 100)):
            start = i * (n_fft // 2)
            end = start + n_fft
            if end > len(audio_data):
                break
            frame = audio_data[start:end]
            fft = np.abs(np.fft.rfft(frame))
            frame_features.append(fft[:n_mfcc * 4])

        if frame_features:
            frame_features = np.array(frame_features)
            embedding = np.concatenate([
                np.mean(frame_features, axis=0),
                np.std(frame_features, axis=0),
            ])
        else:
            embedding = np.zeros(target_dim)

    # Pad or truncate to target dimension
    if len(embedding) < target_dim:
        embedding = np.pad(embedding, (0, target_dim - len(embedding)))
    elif len(embedding) > target_dim:
        embedding = embedding[:target_dim]

    # L2 normalize
    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = embedding / norm

    return embedding.astype(np.float32)


def generate_text_embedding(
    text: str,
    model=None,
    target_dim: int = MFCC_EMBEDDING_DIM,
) -> np.ndarray:
    """
    Generate a text embedding for semantic search.

    When CLAP model is available, uses CLAP text encoder.
    Otherwise, generates a hash-based pseudo-embedding.

    Args:
        text: Input text (query or description).
        model: Pre-loaded CLAP model.
        target_dim: Target dimension.

    Returns:
        Embedding vector.
    """
    if model is not None:
        # Use CLAP text encoder
        try:
            inputs = model.processor(text=[text], return_tensors="pt", padding=True)
            outputs = model.model.get_text_features(**inputs)
            return outputs.detach().numpy().flatten()
        except Exception:
            pass

    # Fallback: hash-based pseudo-embedding
    # Deterministic but not semantically meaningful
    words = text.lower().split()
    embedding = np.zeros(target_dim, dtype=np.float32)

    # Map known meditation keywords to specific regions
    keyword_map = {
        "calm": 0, "peaceful": 1, "meditation": 2, "ambient": 3,
        "healing": 4, "theta": 5, "alpha": 6, "delta": 7,
        "beta": 8, "gamma": 9, "chakra": 10, "nature": 11,
        "rain": 12, "ocean": 13, "focus": 14, "sleep": 15,
        "relaxation": 16, "anxiety": 17, "deep": 18, "binaural": 19,
        "frequency": 20, "singing": 21, "bowl": 22, "drone": 23,
        "pad": 24, "soft": 25, "gentle": 26, "energy": 27,
    }

    for word in words:
        if word in keyword_map:
            idx = keyword_map[word]
            region_start = (idx * target_dim) // len(keyword_map)
            region_end = min(((idx + 1) * target_dim) // len(keyword_map), target_dim)
            embedding[region_start:region_end] += 1.0

        # Hash fallback for unknown words
        h = hash(word) % target_dim
        embedding[h] += 0.5

    norm = np.linalg.norm(embedding)
    if norm > 0:
        embedding = embedding / norm

    return embedding


def _generate_clap_embedding(
    audio_data: np.ndarray,
    sr: int,
    model,
) -> np.ndarray:
    """Generate embedding using CLAP model."""
    try:
        import torch
        inputs = model.processor(
            audios=[audio_data],
            sampling_rate=sr,
            return_tensors="pt",
            padding=True,
        )
        with torch.no_grad():
            outputs = model.model.get_audio_features(**inputs)
        return outputs.numpy().flatten()
    except Exception as e:
        print(f"CLAP embedding failed, falling back to MFCC: {e}")
        return generate_mfcc_embedding(audio_data, sr)


def _generate_audioclip_embedding(
    audio_data: np.ndarray,
    sr: int,
    model,
) -> np.ndarray:
    """Generate embedding using AudioCLIP model."""
    try:
        embedding = model.encode_audio(audio_data, sr)
        return np.array(embedding).flatten()
    except Exception as e:
        print(f"AudioCLIP embedding failed, falling back to MFCC: {e}")
        return generate_mfcc_embedding(audio_data, sr)
