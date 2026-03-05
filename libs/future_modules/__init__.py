"""
Svaraloka Future Modules — Experimental Adapters and Generators

These modules provide interfaces and placeholder implementations
for future adaptive meditation systems:

  1. EEG Adapter         — Brainwave-responsive music selection
  2. Heart Rate Sync     — Heart rate variability–driven tempo
  3. Spatial Audio       — 3D audio positioning (binaural panning)
  4. Nature Ambience     — Procedural nature soundscapes
  5. Chakra Frequency    — Chakra tuning tone generator
  6. Meditation Journey  — Multi-phase guided journey builder
"""

import os
import uuid
import numpy as np
from typing import Dict, Any, List, Optional
from scipy.io import wavfile
from scipy.signal import butter, lfilter


# ==============================================================
# 1. EEG Adapter
# ==============================================================

class EEGAdapter:
    """
    Interface for EEG headset integration.

    Reads brainwave band powers (delta/theta/alpha/beta/gamma)
    and suggests music parameters that promote the target state.
    """

    BANDS = ["delta", "theta", "alpha", "beta", "gamma"]

    def __init__(self, device: str = "muse", target_state: str = "meditation"):
        self.device = device
        self.target_state = target_state
        self._connected = False

    def connect(self) -> bool:
        """Connect to EEG device (stub)."""
        print(f"🧠 EEG: Connecting to {self.device}...")
        self._connected = True  # stub
        return True

    def read_bands(self) -> Dict[str, float]:
        """Read current brainwave band powers (stub returns simulated)."""
        if not self._connected:
            self.connect()
        return {
            "delta": np.random.uniform(0.1, 0.3),
            "theta": np.random.uniform(0.2, 0.5),
            "alpha": np.random.uniform(0.3, 0.7),
            "beta": np.random.uniform(0.1, 0.4),
            "gamma": np.random.uniform(0.05, 0.15),
        }

    def suggest_adjustment(self, bands: Dict[str, float]) -> Dict[str, Any]:
        """Suggest music parameter adjustments based on current EEG state."""
        dominant = max(bands, key=bands.get)  # type: ignore
        target_map = {
            "meditation": {"target": "theta", "binaural_hz": 6},
            "sleep": {"target": "delta", "binaural_hz": 2},
            "focus": {"target": "alpha", "binaural_hz": 10},
            "deep_meditation": {"target": "theta", "binaural_hz": 4},
        }
        target = target_map.get(self.target_state, target_map["meditation"])

        return {
            "current_dominant": dominant,
            "target_band": target["target"],
            "at_target": dominant == target["target"],
            "suggested_binaural_hz": target["binaural_hz"],
            "suggestion": (
                f"Currently in {dominant} state. "
                f"{'Stay the course.' if dominant == target['target'] else f'Adjusting binaural to {target[\"binaural_hz\"]}Hz to promote {target[\"target\"]} waves.'}"
            ),
        }


# ==============================================================
# 2. Heart Rate Sync
# ==============================================================

class HeartRateSync:
    """
    Synchronise music tempo with heart rate variability.

    Lower BPM → slower music → promotes relaxation feedback loop.
    """

    def __init__(self, target_bpm: float = 60):
        self.target_bpm = target_bpm
        self._history: List[float] = []

    def add_reading(self, bpm: float):
        self._history.append(bpm)
        if len(self._history) > 120:
            self._history = self._history[-120:]

    def get_sync_params(self) -> Dict[str, Any]:
        """Return music parameters synced to heart rate."""
        if not self._history:
            current = 72  # default resting
        else:
            current = np.mean(self._history[-10:])

        # Calculate music tempo: slightly below current HR to guide down
        music_tempo = max(40, min(current - 5, self.target_bpm))
        # Modulation depth: slower/deeper breathing cue
        breath_rate = max(4, current / 15)

        return {
            "current_hr": round(float(current), 1),
            "music_tempo": round(float(music_tempo), 1),
            "breath_rate": round(float(breath_rate), 1),
            "target_hr": self.target_bpm,
            "relaxation_progress": round(max(0, 1 - (current - self.target_bpm) / 40), 2),
        }


# ==============================================================
# 3. Spatial Audio Engine
# ==============================================================

class SpatialAudioEngine:
    """
    Generate 3D spatial audio using HRTF-like binaural panning.

    Creates spatial movement (orbiting, rising, expanding) through
    stereo channel manipulation.
    """

    def __init__(self, sr: int = 44100):
        self.sr = sr

    def orbit(
        self,
        audio: np.ndarray,
        period: float = 10.0,
        depth: float = 0.8,
    ) -> np.ndarray:
        """Apply orbiting spatial effect (sound circles around the listener)."""
        n = len(audio)
        t = np.linspace(0, n / self.sr, n, endpoint=False)

        # Panning curves (sine/cosine)
        pan_l = 0.5 + depth * 0.5 * np.cos(2 * np.pi * t / period)
        pan_r = 0.5 + depth * 0.5 * np.sin(2 * np.pi * t / period)

        left = audio * pan_l
        right = audio * pan_r

        return np.column_stack([left, right])

    def rise(
        self,
        audio: np.ndarray,
        duration_fraction: float = 1.0,
    ) -> np.ndarray:
        """Apply rising spatial effect (sound moves upward)."""
        n = int(len(audio) * duration_fraction)
        # Simulate elevation by shifting spectral content
        t = np.linspace(0, 1, n, endpoint=False)
        # High-shelf boost increases over time
        left = audio[:n] * (0.7 + 0.3 * t)
        right = audio[:n] * (0.7 + 0.3 * (1 - t * 0.5))

        stereo = np.column_stack([left, right])
        if n < len(audio):
            remaining = np.column_stack([audio[n:]] * 2)
            stereo = np.vstack([stereo, remaining])
        return stereo

    def save_stereo(self, stereo: np.ndarray, path: str):
        """Save stereo array to WAV."""
        peak = np.max(np.abs(stereo)) + 1e-10
        norm = (stereo / peak * 0.85 * 32767).astype(np.int16)
        wavfile.write(path, self.sr, norm)
        return path


# ==============================================================
# 4. Nature Ambience Generator
# ==============================================================

class NatureAmbienceGenerator:
    """
    Procedural nature soundscape generator.

    Generates rain, ocean waves, wind, birdsong, and forest textures
    using filtered noise and modulated sine waves.
    """

    def __init__(self, sr: int = 44100, output_dir: str = "/app/output"):
        self.sr = sr
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(
        self,
        scene: str = "rain",
        duration: int = 60,
        intensity: float = 0.7,
    ) -> Dict[str, Any]:
        """Generate a nature ambience track."""
        n = duration * self.sr
        t = np.linspace(0, duration, n, endpoint=False)

        generators = {
            "rain": self._rain,
            "ocean": self._ocean,
            "wind": self._wind,
            "forest": self._forest,
            "river": self._river,
        }
        gen_fn = generators.get(scene, self._rain)
        audio = gen_fn(t, n, intensity)

        # Fade in/out
        fade = min(self.sr * 3, n // 4)
        audio[:fade] *= np.linspace(0, 1, fade)
        audio[-fade:] *= np.linspace(1, 0, fade)

        # Save
        fid = str(uuid.uuid4())[:8]
        fname = f"nature_{scene}_{fid}.wav"
        fpath = os.path.join(self.output_dir, fname)
        peak = np.max(np.abs(audio)) + 1e-10
        wavfile.write(fpath, self.sr, (audio / peak * 0.85 * 32767).astype(np.int16))

        return {
            "file_path": fpath,
            "filename": fname,
            "scene": scene,
            "duration": duration,
            "intensity": intensity,
            "sample_rate": self.sr,
        }

    def _rain(self, t, n, intensity):
        noise = np.random.randn(n) * intensity
        return self._lowpass(noise, 3000) + self._lowpass(np.random.randn(n) * 0.2, 800)

    def _ocean(self, t, n, intensity):
        wave_mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.08 * t)
        noise = np.random.randn(n) * intensity * wave_mod
        return self._lowpass(noise, 1500) + 0.1 * np.sin(2 * np.pi * 55 * t) * wave_mod

    def _wind(self, t, n, intensity):
        noise = np.random.randn(n) * intensity
        mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.03 * t + np.random.random() * 6)
        return self._bandpass(noise * mod, 200, 2000)

    def _forest(self, t, n, intensity):
        base = self._lowpass(np.random.randn(n) * 0.2, 1000)
        # Bird-like chirps (random bursts of high sine)
        birds = np.zeros(n)
        for _ in range(int(n / self.sr * 2)):
            start = np.random.randint(0, max(1, n - self.sr))
            dur = np.random.randint(self.sr // 20, self.sr // 5)
            freq = np.random.uniform(2000, 5000)
            end = min(start + dur, n)
            birds[start:end] += 0.15 * np.sin(2 * np.pi * freq * t[start:end])
        return base + birds * intensity

    def _river(self, t, n, intensity):
        noise = np.random.randn(n) * intensity
        mod = 0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * t)
        return self._bandpass(noise * mod, 100, 3000)

    def _lowpass(self, data, cutoff, order=4):
        nyq = self.sr / 2
        b, a = butter(order, min(cutoff / nyq, 0.99), btype="low")
        return lfilter(b, a, data).astype(np.float64)

    def _bandpass(self, data, low, high, order=3):
        nyq = self.sr / 2
        b, a = butter(order, [max(low / nyq, 0.01), min(high / nyq, 0.99)], btype="band")
        return lfilter(b, a, data).astype(np.float64)


# ==============================================================
# 5. Chakra Frequency Generator
# ==============================================================

CHAKRA_TONES = {
    "root":       {"freq": 256.0, "color": "red",    "note": "C", "mantra": "LAM"},
    "sacral":     {"freq": 288.0, "color": "orange", "note": "D", "mantra": "VAM"},
    "solar":      {"freq": 320.0, "color": "yellow", "note": "E", "mantra": "RAM"},
    "heart":      {"freq": 341.3, "color": "green",  "note": "F", "mantra": "YAM"},
    "throat":     {"freq": 384.0, "color": "blue",   "note": "G", "mantra": "HAM"},
    "third_eye":  {"freq": 426.7, "color": "indigo", "note": "A", "mantra": "OM"},
    "crown":      {"freq": 480.0, "color": "violet", "note": "B", "mantra": "AUM"},
}


class ChakraFrequencyGenerator:
    """Generate pure chakra frequency tones with harmonics."""

    def __init__(self, sr: int = 44100, output_dir: str = "/app/output"):
        self.sr = sr
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(
        self,
        chakra: str = "heart",
        duration: int = 60,
        harmonics: int = 3,
        with_pad: bool = True,
    ) -> Dict[str, Any]:
        info = CHAKRA_TONES.get(chakra, CHAKRA_TONES["heart"])
        freq = info["freq"]
        n = duration * self.sr
        t = np.linspace(0, duration, n, endpoint=False)

        audio = np.zeros(n)

        # Fundamental + harmonics
        for h in range(1, harmonics + 1):
            amp = 0.5 / h
            mod = 0.5 + 0.5 * np.sin(2 * np.pi * (0.03 * h) * t)
            audio += amp * mod * np.sin(2 * np.pi * freq * h * t)

        # Optional warm pad
        if with_pad:
            sub = freq / 2
            for d in [0.99, 1.0, 1.01]:
                audio += 0.08 * np.sin(2 * np.pi * sub * d * t)
            audio = self._lowpass(audio, 1200)

        # Fade
        fade = min(self.sr * 3, n // 4)
        audio[:fade] *= np.linspace(0, 1, fade)
        audio[-fade:] *= np.linspace(1, 0, fade)

        # Save
        fid = str(uuid.uuid4())[:8]
        fname = f"chakra_{chakra}_{fid}.wav"
        fpath = os.path.join(self.output_dir, fname)
        peak = np.max(np.abs(audio)) + 1e-10
        wavfile.write(fpath, self.sr, (audio / peak * 0.85 * 32767).astype(np.int16))

        return {
            "file_path": fpath,
            "filename": fname,
            "chakra": chakra,
            "frequency": freq,
            "duration": duration,
            **info,
        }

    def _lowpass(self, data, cutoff, order=4):
        nyq = self.sr / 2
        b, a = butter(order, min(cutoff / nyq, 0.99), btype="low")
        return lfilter(b, a, data).astype(np.float64)


# ==============================================================
# 6. Meditation Journey Generator
# ==============================================================

class MeditationJourneyGenerator:
    """
    Build multi-phase guided meditation journeys.

    A journey consists of sequential phases, each with its own
    audio parameters (frequency, style, duration).
    """

    PRESETS = {
        "morning_awakening": {
            "title": "Morning Awakening Journey",
            "phases": [
                {"name": "Gentle Wake", "duration": 120, "style": "ambient", "frequency": 136.1},
                {"name": "Breath Activation", "duration": 180, "style": "meditation", "frequency": 256},
                {"name": "Alpha Focus", "duration": 300, "style": "focus", "frequency": None, "binaural_hz": 10},
                {"name": "Intention Setting", "duration": 120, "style": "ambient", "frequency": 528},
                {"name": "Integration", "duration": 60, "style": "ambient", "frequency": 432},
            ],
        },
        "deep_sleep": {
            "title": "Deep Sleep Journey",
            "phases": [
                {"name": "Settling", "duration": 180, "style": "sleep", "frequency": 174},
                {"name": "Body Scan", "duration": 300, "style": "healing", "frequency": 285},
                {"name": "Theta Transition", "duration": 300, "style": "drone", "frequency": None, "binaural_hz": 6},
                {"name": "Delta Sleep", "duration": 600, "style": "sleep", "frequency": None, "binaural_hz": 2},
                {"name": "Sustain", "duration": 420, "style": "drone", "frequency": 55},
            ],
        },
        "stress_relief": {
            "title": "Stress Relief Journey",
            "phases": [
                {"name": "Grounding", "duration": 120, "style": "nature", "frequency": 256},
                {"name": "Heart Opening", "duration": 240, "style": "healing", "frequency": 528},
                {"name": "Release", "duration": 300, "style": "meditation", "frequency": 396},
                {"name": "Restoration", "duration": 240, "style": "ambient", "frequency": 639},
                {"name": "Peace", "duration": 120, "style": "ambient", "frequency": 432},
            ],
        },
        "chakra_alignment": {
            "title": "Full Chakra Alignment",
            "phases": [
                {"name": "Root (Muladhara)", "duration": 180, "style": "chakra", "frequency": 256},
                {"name": "Sacral (Svadhisthana)", "duration": 180, "style": "chakra", "frequency": 288},
                {"name": "Solar (Manipura)", "duration": 180, "style": "chakra", "frequency": 320},
                {"name": "Heart (Anahata)", "duration": 180, "style": "chakra", "frequency": 341.3},
                {"name": "Throat (Vishuddha)", "duration": 180, "style": "chakra", "frequency": 384},
                {"name": "Third Eye (Ajna)", "duration": 180, "style": "chakra", "frequency": 426.7},
                {"name": "Crown (Sahasrara)", "duration": 180, "style": "chakra", "frequency": 480},
            ],
        },
    }

    def get_journey(self, preset: str) -> Optional[Dict[str, Any]]:
        """Get a preset journey template."""
        journey = self.PRESETS.get(preset)
        if journey:
            total = sum(p["duration"] for p in journey["phases"])
            return {**journey, "total_duration": total, "phase_count": len(journey["phases"])}
        return None

    def list_presets(self) -> List[Dict[str, Any]]:
        """List all available journey presets."""
        return [
            {"key": k, "title": v["title"], "phases": len(v["phases"]),
             "total_duration": sum(p["duration"] for p in v["phases"])}
            for k, v in self.PRESETS.items()
        ]

    def build_custom(
        self,
        intention: str,
        total_duration: int = 1800,
        phases: int = 5,
    ) -> Dict[str, Any]:
        """Build a custom journey based on intention."""
        phase_dur = total_duration // phases
        intent_lower = intention.lower()

        # Smart defaults based on intention
        if "sleep" in intent_lower:
            base = self.PRESETS["deep_sleep"]
        elif "stress" in intent_lower or "anxiety" in intent_lower:
            base = self.PRESETS["stress_relief"]
        elif "chakra" in intent_lower:
            base = self.PRESETS["chakra_alignment"]
        else:
            base = self.PRESETS["morning_awakening"]

        # Scale phase durations
        total_base = sum(p["duration"] for p in base["phases"])
        scale = total_duration / total_base

        scaled_phases = []
        for p in base["phases"]:
            scaled_phases.append({**p, "duration": max(30, int(p["duration"] * scale))})

        return {
            "title": f"Custom: {intention}",
            "phases": scaled_phases,
            "total_duration": sum(p["duration"] for p in scaled_phases),
            "phase_count": len(scaled_phases),
            "based_on": base["title"],
        }
