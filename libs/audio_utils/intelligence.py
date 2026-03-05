"""
Svaraloka — AI Engine 1: Music Intelligence Engine

Analyzes every track and extracts comprehensive audio features.

Extracts:
  - tempo / BPM
  - key / scale
  - frequency spectrum
  - harmonic complexity
  - instrument type detection
  - emotion score
  - energy score
  - calmness score

Tools: librosa, numpy, scipy
"""

import numpy as np
from typing import Dict, Any, List, Optional

try:
    import librosa
except ImportError:
    librosa = None

try:
    from scipy import signal, stats
except ImportError:
    signal = None
    stats = None


# ─── Instrument Profiles (spectral centroid / bandwidth ranges) ─
INSTRUMENT_PROFILES = {
    "singing_bowls": {"centroid": (200, 1200), "bandwidth": (100, 800), "flatness": (0.0, 0.02)},
    "pads_synth": {"centroid": (300, 2000), "bandwidth": (500, 3000), "flatness": (0.01, 0.1)},
    "flute": {"centroid": (800, 3000), "bandwidth": (200, 1000), "flatness": (0.0, 0.03)},
    "piano": {"centroid": (500, 4000), "bandwidth": (300, 2000), "flatness": (0.001, 0.02)},
    "nature_sounds": {"centroid": (1000, 6000), "bandwidth": (2000, 8000), "flatness": (0.1, 0.5)},
    "drone": {"centroid": (100, 500), "bandwidth": (50, 400), "flatness": (0.0, 0.01)},
    "bells_chimes": {"centroid": (2000, 8000), "bandwidth": (500, 3000), "flatness": (0.0, 0.05)},
    "strings": {"centroid": (400, 3000), "bandwidth": (200, 1500), "flatness": (0.005, 0.03)},
}

# ─── Emotion mapping from audio features ────────────────
EMOTION_MAP = {
    "peaceful": {"energy_max": 0.3, "tempo_max": 90, "brightness_max": 0.4},
    "uplifting": {"energy_min": 0.4, "tempo_min": 100, "brightness_min": 0.5},
    "melancholic": {"energy_max": 0.4, "tempo_max": 80, "minor": True},
    "energizing": {"energy_min": 0.6, "tempo_min": 110, "brightness_min": 0.6},
    "meditative": {"energy_max": 0.25, "tempo_max": 75, "harmonic_min": 0.6},
    "healing": {"energy_max": 0.35, "tempo_max": 85, "harmonic_min": 0.5},
    "focused": {"energy_min": 0.2, "energy_max": 0.5, "tempo_min": 60, "tempo_max": 100},
}


class MusicIntelligenceEngine:
    """
    Comprehensive audio analyzer that extracts rich musical features
    from meditation and ambient music tracks.
    """

    def analyze(self, audio: np.ndarray, sr: int = 22050) -> Dict[str, Any]:
        """Full analysis pipeline for a single track."""
        if librosa is None:
            return self._fallback_analysis(audio, sr)

        features: Dict[str, Any] = {}

        # Basic features
        features["duration"] = float(len(audio) / sr)
        features["sample_rate"] = sr

        # Tempo / BPM
        features.update(self._extract_tempo(audio, sr))

        # Key / Scale
        features.update(self._extract_key(audio, sr))

        # Frequency spectrum
        features.update(self._extract_spectrum(audio, sr))

        # Harmonic complexity
        features.update(self._extract_harmonic(audio, sr))

        # Energy scores
        features.update(self._extract_energy(audio, sr))

        # Instrument detection
        features["instruments"] = self._detect_instruments(features)

        # Emotion / mood scores
        features.update(self._compute_emotion_scores(features))

        # Calmness score (composite)
        features["calmness_score"] = self._compute_calmness(features)

        # Auto-category
        features["auto_category"] = self._auto_categorize(features)

        return features

    def _extract_tempo(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract tempo and onset strength."""
        try:
            tempo, beat_frames = librosa.beat.beat_track(y=audio, sr=sr)
            onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
            return {
                "bpm": float(tempo[0]) if hasattr(tempo, '__len__') else float(tempo),
                "beat_count": len(beat_frames),
                "onset_strength_mean": float(np.mean(onset_env)),
                "onset_strength_std": float(np.std(onset_env)),
                "rhythmic_regularity": float(np.std(np.diff(beat_frames))) if len(beat_frames) > 1 else 0.0,
            }
        except Exception:
            return {"bpm": 0.0, "beat_count": 0, "onset_strength_mean": 0.0, "onset_strength_std": 0.0, "rhythmic_regularity": 0.0}

    def _extract_key(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detect musical key and scale (major/minor)."""
        try:
            chroma = librosa.feature.chroma_cqt(y=audio, sr=sr)
            chroma_mean = np.mean(chroma, axis=1)

            # Key names
            keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

            # Major and minor profiles (Krumhansl)
            major_profile = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
            minor_profile = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]

            best_corr = -1
            best_key = 'C'
            is_minor = False

            for i in range(12):
                rotated = np.roll(chroma_mean, -i)
                corr_major = float(np.corrcoef(rotated, major_profile)[0, 1])
                corr_minor = float(np.corrcoef(rotated, minor_profile)[0, 1])

                if corr_major > best_corr:
                    best_corr = corr_major
                    best_key = keys[i]
                    is_minor = False
                if corr_minor > best_corr:
                    best_corr = corr_minor
                    best_key = keys[i]
                    is_minor = True

            return {
                "key": best_key,
                "scale": "minor" if is_minor else "major",
                "key_confidence": round(best_corr, 3),
                "chroma_distribution": chroma_mean.tolist(),
            }
        except Exception:
            return {"key": "unknown", "scale": "unknown", "key_confidence": 0.0, "chroma_distribution": []}

    def _extract_spectrum(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract frequency spectrum features."""
        try:
            spectral_centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=sr)[0]
            spectral_rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr)[0]
            spectral_flatness = librosa.feature.spectral_flatness(y=audio)[0]
            zcr = librosa.feature.zero_crossing_rate(audio)[0]

            # Frequency bands energy
            S = np.abs(librosa.stft(audio))
            freqs = librosa.fft_frequencies(sr=sr)

            sub_bass = float(np.mean(S[(freqs >= 20) & (freqs < 60)])) if np.any((freqs >= 20) & (freqs < 60)) else 0
            bass = float(np.mean(S[(freqs >= 60) & (freqs < 250)])) if np.any((freqs >= 60) & (freqs < 250)) else 0
            mid = float(np.mean(S[(freqs >= 250) & (freqs < 2000)])) if np.any((freqs >= 250) & (freqs < 2000)) else 0
            high = float(np.mean(S[(freqs >= 2000) & (freqs < 6000)])) if np.any((freqs >= 2000) & (freqs < 6000)) else 0
            presence = float(np.mean(S[(freqs >= 6000)])) if np.any(freqs >= 6000) else 0

            # Dominant frequency
            mean_spectrum = np.mean(S, axis=1)
            dom_idx = np.argmax(mean_spectrum)
            dominant_freq = float(freqs[dom_idx]) if dom_idx < len(freqs) else 0

            return {
                "spectral_centroid": float(np.mean(spectral_centroid)),
                "spectral_bandwidth": float(np.mean(spectral_bandwidth)),
                "spectral_rolloff": float(np.mean(spectral_rolloff)),
                "spectral_flatness": float(np.mean(spectral_flatness)),
                "zero_crossing_rate": float(np.mean(zcr)),
                "brightness": float(np.mean(spectral_centroid) / (sr / 2)),
                "dominant_frequency": dominant_freq,
                "frequency_bands": {
                    "sub_bass": sub_bass, "bass": bass, "mid": mid,
                    "high": high, "presence": presence,
                },
            }
        except Exception:
            return {"spectral_centroid": 0, "spectral_bandwidth": 0, "spectral_rolloff": 0,
                    "spectral_flatness": 0, "zero_crossing_rate": 0, "brightness": 0,
                    "dominant_frequency": 0, "frequency_bands": {}}

    def _extract_harmonic(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract harmonic content metrics."""
        try:
            harmonic, percussive = librosa.effects.hpss(audio)
            h_energy = float(np.sum(harmonic ** 2))
            p_energy = float(np.sum(percussive ** 2))
            total = h_energy + p_energy + 1e-10

            tonnetz = librosa.feature.tonnetz(y=harmonic, sr=sr)

            return {
                "harmonic_ratio": round(h_energy / total, 4),
                "percussive_ratio": round(p_energy / total, 4),
                "harmonic_complexity": round(float(np.std(tonnetz)), 4),
                "tonnetz_mean": [round(float(x), 4) for x in np.mean(tonnetz, axis=1)],
            }
        except Exception:
            return {"harmonic_ratio": 0.5, "percussive_ratio": 0.5, "harmonic_complexity": 0, "tonnetz_mean": []}

    def _extract_energy(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Compute energy-related scores."""
        try:
            rms = librosa.feature.rms(y=audio)[0]
            rms_norm = rms / (np.max(rms) + 1e-10)

            return {
                "rms_energy": float(np.mean(rms)),
                "energy_score": float(np.mean(rms_norm)),
                "energy_variance": float(np.var(rms_norm)),
                "dynamic_range": float(np.max(rms) - np.min(rms)),
                "loudness_db": float(20 * np.log10(np.mean(rms) + 1e-10)),
            }
        except Exception:
            return {"rms_energy": 0, "energy_score": 0, "energy_variance": 0, "dynamic_range": 0, "loudness_db": -60}

    def _detect_instruments(self, features: Dict[str, Any]) -> List[str]:
        """Heuristic instrument detection from spectral features."""
        detected = []
        centroid = features.get("spectral_centroid", 0)
        bandwidth = features.get("spectral_bandwidth", 0)
        flatness = features.get("spectral_flatness", 0)

        for name, profile in INSTRUMENT_PROFILES.items():
            c_lo, c_hi = profile["centroid"]
            b_lo, b_hi = profile["bandwidth"]
            f_lo, f_hi = profile["flatness"]

            if c_lo <= centroid <= c_hi and b_lo <= bandwidth <= b_hi and f_lo <= flatness <= f_hi:
                detected.append(name)

        return detected if detected else ["ambient"]

    def _compute_emotion_scores(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Compute emotion scores from audio features."""
        energy = features.get("energy_score", 0.5)
        tempo = features.get("bpm", 60)
        brightness = features.get("brightness", 0.3)
        harmonic = features.get("harmonic_ratio", 0.5)
        is_minor = features.get("scale") == "minor"

        scores = {}
        for emotion, criteria in EMOTION_MAP.items():
            score = 1.0
            if "energy_max" in criteria and energy > criteria["energy_max"]:
                score *= max(0, 1 - (energy - criteria["energy_max"]) * 3)
            if "energy_min" in criteria and energy < criteria["energy_min"]:
                score *= max(0, 1 - (criteria["energy_min"] - energy) * 3)
            if "tempo_max" in criteria and tempo > criteria["tempo_max"]:
                score *= max(0, 1 - (tempo - criteria["tempo_max"]) / 100)
            if "tempo_min" in criteria and tempo < criteria["tempo_min"]:
                score *= max(0, 1 - (criteria["tempo_min"] - tempo) / 100)
            if "brightness_max" in criteria and brightness > criteria["brightness_max"]:
                score *= max(0, 1 - (brightness - criteria["brightness_max"]) * 3)
            if "brightness_min" in criteria and brightness < criteria["brightness_min"]:
                score *= max(0, 1 - (criteria["brightness_min"] - brightness) * 3)
            if "harmonic_min" in criteria and harmonic < criteria["harmonic_min"]:
                score *= max(0, 1 - (criteria["harmonic_min"] - harmonic) * 3)
            if criteria.get("minor") and not is_minor:
                score *= 0.5

            scores[f"emotion_{emotion}"] = round(max(0, min(1, score)), 3)

        return scores

    def _compute_calmness(self, features: Dict[str, Any]) -> float:
        """Composite calmness score (0-1)."""
        energy = 1 - features.get("energy_score", 0.5)
        tempo_calm = max(0, 1 - features.get("bpm", 60) / 150)
        harmonic = features.get("harmonic_ratio", 0.5)
        low_zcr = max(0, 1 - features.get("zero_crossing_rate", 0.05) * 10)
        low_brightness = max(0, 1 - features.get("brightness", 0.3))

        return round(0.3 * energy + 0.2 * tempo_calm + 0.2 * harmonic + 0.15 * low_zcr + 0.15 * low_brightness, 3)

    def _auto_categorize(self, features: Dict[str, Any]) -> str:
        """Auto-categorize track based on features."""
        calmness = features.get("calmness_score", 0.5)
        energy = features.get("energy_score", 0.3)
        bpm = features.get("bpm", 60)
        harmonic = features.get("harmonic_ratio", 0.5)
        instruments = features.get("instruments", [])

        if "nature_sounds" in instruments:
            return "nature_ambience"
        if calmness > 0.75 and harmonic > 0.7:
            return "meditation"
        if calmness > 0.7 and bpm < 60:
            return "healing"
        if energy > 0.5 and bpm > 100:
            return "motivational"
        if calmness > 0.6:
            return "ambient"
        if "drone" in instruments:
            return "drone"

        return "meditation"

    def _fallback_analysis(self, audio: np.ndarray, sr: int) -> Dict[str, Any]:
        """Basic analysis without librosa."""
        rms = float(np.sqrt(np.mean(audio ** 2)))
        return {
            "duration": len(audio) / sr,
            "sample_rate": sr,
            "rms_energy": rms,
            "energy_score": min(1, rms * 5),
            "calmness_score": max(0, 1 - rms * 5),
            "bpm": 0, "key": "unknown", "scale": "unknown",
            "instruments": ["unknown"],
            "auto_category": "ambient",
        }
