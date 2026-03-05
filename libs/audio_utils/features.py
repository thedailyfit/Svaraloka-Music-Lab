"""
Audio feature extraction for meditation music analysis.
Extracts tempo, frequency spectrum, harmonics, mood tags, and more.
"""

import numpy as np
from typing import Dict, Any, List, Optional

try:
    import librosa
except ImportError:
    librosa = None


# Mood classification based on audio features
MOOD_RULES = {
    "calm": {"tempo_max": 80, "spectral_centroid_max": 2000},
    "peaceful": {"tempo_max": 70, "spectral_centroid_max": 1500},
    "energizing": {"tempo_min": 100, "spectral_centroid_min": 2500},
    "deep": {"tempo_max": 60, "spectral_centroid_max": 1000},
    "ambient": {"tempo_max": 90, "rms_max": 0.1},
    "meditative": {"tempo_max": 75, "spectral_centroid_max": 1800},
    "healing": {"tempo_max": 65, "spectral_centroid_max": 1200},
    "focus": {"tempo_min": 80, "tempo_max": 120},
}


def extract_features(
    audio_data: np.ndarray,
    sr: int = 22050,
) -> Dict[str, Any]:
    """
    Extract comprehensive audio features from audio data.

    Args:
        audio_data: Audio numpy array (mono).
        sr: Sample rate.

    Returns:
        Dictionary of extracted features.
    """
    if librosa is None:
        return _extract_features_fallback(audio_data, sr)

    features = {}

    # Duration
    features["duration"] = len(audio_data) / sr

    # Tempo (BPM)
    tempo, _ = librosa.beat.beat_track(y=audio_data, sr=sr)
    features["tempo"] = float(np.round(tempo, 1)) if np.isscalar(tempo) else float(np.round(tempo[0], 1))

    # RMS Energy
    rms = librosa.feature.rms(y=audio_data)[0]
    features["rms_mean"] = float(np.mean(rms))
    features["rms_std"] = float(np.std(rms))

    # Spectral Centroid (brightness)
    spectral_centroid = librosa.feature.spectral_centroid(y=audio_data, sr=sr)[0]
    features["spectral_centroid_mean"] = float(np.mean(spectral_centroid))

    # Spectral Bandwidth
    spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio_data, sr=sr)[0]
    features["spectral_bandwidth_mean"] = float(np.mean(spectral_bandwidth))

    # Spectral Rolloff
    spectral_rolloff = librosa.feature.spectral_rolloff(y=audio_data, sr=sr)[0]
    features["spectral_rolloff_mean"] = float(np.mean(spectral_rolloff))

    # Zero Crossing Rate
    zcr = librosa.feature.zero_crossing_rate(y=audio_data)[0]
    features["zero_crossing_rate"] = float(np.mean(zcr))

    # MFCCs
    mfccs = librosa.feature.mfcc(y=audio_data, sr=sr, n_mfcc=13)
    for i in range(13):
        features[f"mfcc_{i}"] = float(np.mean(mfccs[i]))

    # Chroma features
    chroma = librosa.feature.chroma_stft(y=audio_data, sr=sr)
    features["chroma_mean"] = float(np.mean(chroma))

    # Spectral Contrast
    contrast = librosa.feature.spectral_contrast(y=audio_data, sr=sr)
    features["spectral_contrast_mean"] = float(np.mean(contrast))

    # Harmonic/Percussive separation
    harmonic, percussive = librosa.effects.hpss(audio_data)
    features["harmonic_ratio"] = float(
        np.sum(np.abs(harmonic)) / (np.sum(np.abs(audio_data)) + 1e-10)
    )

    # Dominant frequency
    fft = np.fft.fft(audio_data)
    freqs = np.fft.fftfreq(len(fft), 1 / sr)
    magnitude = np.abs(fft)
    positive = freqs > 0
    dominant_idx = np.argmax(magnitude[positive])
    features["dominant_frequency"] = float(freqs[positive][dominant_idx])

    return features


def extract_metadata(
    audio_data: np.ndarray,
    sr: int = 22050,
    title: str = "",
    file_path: str = "",
) -> Dict[str, Any]:
    """
    Extract full metadata including features and mood tags.

    Returns:
        Complete metadata dictionary ready for database storage.
    """
    features = extract_features(audio_data, sr)
    mood_tags = classify_mood(features)

    return {
        "title": title,
        "file_path": file_path,
        "duration": features.get("duration", 0),
        "sample_rate": sr,
        "bpm": features.get("tempo", 0),
        "dominant_frequency": features.get("dominant_frequency", 0),
        "spectral_centroid": features.get("spectral_centroid_mean", 0),
        "rms_energy": features.get("rms_mean", 0),
        "harmonic_ratio": features.get("harmonic_ratio", 0),
        "mood_tags": mood_tags,
        "features": features,
    }


def classify_mood(features: Dict[str, Any]) -> List[str]:
    """
    Classify mood tags based on extracted audio features.

    Returns:
        List of mood tag strings.
    """
    tags = []
    tempo = features.get("tempo", 0)
    centroid = features.get("spectral_centroid_mean", 0)
    rms = features.get("rms_mean", 0)

    for mood, rules in MOOD_RULES.items():
        match = True
        if "tempo_max" in rules and tempo > rules["tempo_max"]:
            match = False
        if "tempo_min" in rules and tempo < rules["tempo_min"]:
            match = False
        if "spectral_centroid_max" in rules and centroid > rules["spectral_centroid_max"]:
            match = False
        if "spectral_centroid_min" in rules and centroid < rules["spectral_centroid_min"]:
            match = False
        if "rms_max" in rules and rms > rules["rms_max"]:
            match = False
        if match:
            tags.append(mood)

    return tags if tags else ["neutral"]


def _extract_features_fallback(
    audio_data: np.ndarray,
    sr: int = 22050,
) -> Dict[str, Any]:
    """Minimal feature extraction without librosa."""
    features = {
        "duration": len(audio_data) / sr,
        "rms_mean": float(np.sqrt(np.mean(audio_data**2))),
        "rms_std": float(np.std(np.abs(audio_data))),
        "zero_crossing_rate": float(
            np.mean(np.abs(np.diff(np.sign(audio_data)))) / 2
        ),
    }

    # FFT-based features
    fft = np.fft.fft(audio_data)
    freqs = np.fft.fftfreq(len(fft), 1 / sr)
    magnitude = np.abs(fft)
    positive = freqs > 0

    if np.any(positive):
        pos_freqs = freqs[positive]
        pos_mag = magnitude[positive]
        dominant_idx = np.argmax(pos_mag)
        features["dominant_frequency"] = float(pos_freqs[dominant_idx])

        # Spectral centroid approximation
        total_mag = np.sum(pos_mag) + 1e-10
        features["spectral_centroid_mean"] = float(
            np.sum(pos_freqs * pos_mag) / total_mag
        )

    # Estimate tempo as 0 for fallback
    features["tempo"] = 0.0

    return features
