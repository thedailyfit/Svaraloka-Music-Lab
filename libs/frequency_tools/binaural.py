"""
Binaural beat generator.

Binaural beats work by playing slightly different frequencies in each ear.
The brain perceives a third tone at the frequency difference, which can
influence brainwave patterns.

Formula:
  Left ear  = base_frequency
  Right ear = base_frequency + beat_frequency
  Perceived beat = beat_frequency

Usage:
  gen = BinauralGenerator()
  result = gen.generate(wave_type="theta", duration=300)
  # → stereo WAV at result["file_path"]

Dependencies: numpy, soundfile
"""

import os
import uuid
import numpy as np
from typing import Dict, Any, Optional

import soundfile as sf


# Brainwave frequency ranges
BRAINWAVE_TABLE = {
    "delta": {
        "range": (1, 4),
        "default": 2,
        "description": "Deep sleep, healing, regeneration",
        "use_cases": ["deep sleep", "pain relief", "healing", "unconscious mind"],
    },
    "theta": {
        "range": (4, 8),
        "default": 6,
        "description": "Deep meditation, creativity, REM sleep",
        "use_cases": ["meditation", "creativity", "intuition", "deep relaxation"],
    },
    "alpha": {
        "range": (8, 12),
        "default": 10,
        "description": "Relaxation, calm focus, light meditation",
        "use_cases": ["relaxation", "stress relief", "light meditation", "flow state"],
    },
    "beta": {
        "range": (12, 30),
        "default": 20,
        "description": "Active thinking, focus, concentration",
        "use_cases": ["focus", "concentration", "problem solving", "active thinking"],
    },
    "gamma": {
        "range": (30, 80),
        "default": 40,
        "description": "Higher awareness, peak concentration",
        "use_cases": ["peak awareness", "cognitive enhancement", "learning"],
    },
}


class BinauralGenerator:
    """
    Generate binaural beat audio files.

    Creates stereo WAV files where:
    - Left channel: base frequency sine wave
    - Right channel: base frequency + beat frequency sine wave

    The listener perceives a pulsating beat at the difference frequency,
    which can promote specific brainwave states.
    """

    def __init__(self, output_dir: str = "./output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(
        self,
        base_frequency: float = 200.0,
        beat_frequency: float = 6.0,
        duration: int = 300,
        sr: int = 44100,
        wave_type: Optional[str] = None,
        title: Optional[str] = None,
        volume: float = 0.8,
        add_ambient: bool = True,
    ) -> Dict[str, Any]:
        """
        Generate a binaural beat stereo WAV.

        Args:
            base_frequency: Base carrier frequency (Hz). 100-500 Hz recommended.
            beat_frequency: Binaural beat frequency (Hz).
            duration: Duration in seconds.
            sr: Sample rate (44100 recommended for quality).
            wave_type: Brainwave type (delta/theta/alpha/beta/gamma).
                       Overrides beat_frequency if set.
            title: Optional title for the track.
            volume: Output volume (0-1).
            add_ambient: Add subtle ambient pad behind the binaural tone.

        Returns:
            Dictionary with file path, metadata, and safety warnings.
        """
        # If wave_type specified, use its default frequency
        if wave_type and wave_type in BRAINWAVE_TABLE:
            beat_frequency = BRAINWAVE_TABLE[wave_type]["default"]

        # Validate
        if beat_frequency < 0.5 or beat_frequency > 80:
            raise ValueError("Beat frequency must be between 0.5 and 80 Hz")
        if base_frequency < 20 or base_frequency > 1000:
            raise ValueError("Base frequency must be between 20 and 1000 Hz")

        # Detect wave type
        detected_type = wave_type or self._detect_wave_type(beat_frequency)

        # Generate time array
        n_samples = duration * sr
        t = np.linspace(0, duration, n_samples, endpoint=False)

        # ── Generate stereo binaural beat ────────────────
        left = volume * np.sin(2 * np.pi * base_frequency * t)
        right = volume * np.sin(2 * np.pi * (base_frequency + beat_frequency) * t)

        # Add subtle ambient pad
        if add_ambient:
            ambient = self._generate_ambient_pad(t, base_frequency, sr)
            left = left + ambient * 0.15
            right = right + ambient * 0.15

        # ── Fade in/out (5 seconds) ──────────────────────
        fade_samples = min(sr * 5, n_samples // 4)
        fade_in = np.linspace(0, 1, fade_samples)
        fade_out = np.linspace(1, 0, fade_samples)
        left[:fade_samples] *= fade_in
        left[-fade_samples:] *= fade_out
        right[:fade_samples] *= fade_in
        right[-fade_samples:] *= fade_out

        # ── Create stereo array (samples × 2) ───────────
        stereo = np.column_stack([left, right]).astype(np.float32)

        # Normalize to [-0.9, 0.9]
        peak = np.max(np.abs(stereo))
        if peak > 0:
            stereo = stereo / peak * 0.9

        # ── Save using soundfile ─────────────────────────
        if not title:
            title = f"{detected_type.capitalize()} Binaural Beat {base_frequency:.0f}Hz"

        file_id = str(uuid.uuid4())[:8]
        filename = f"binaural_{detected_type}_{file_id}.wav"
        file_path = os.path.join(self.output_dir, filename)

        sf.write(file_path, stereo, sr, subtype="PCM_16")

        brainwave_info = BRAINWAVE_TABLE.get(detected_type, {})

        return {
            "file_path": file_path,
            "filename": filename,
            "title": title,
            "duration": duration,
            "sample_rate": sr,
            "base_frequency": base_frequency,
            "beat_frequency": beat_frequency,
            "wave_type": detected_type,
            "description": brainwave_info.get("description", ""),
            "use_cases": brainwave_info.get("use_cases", []),
            "channels": 2,
            "method": "binaural_synthesis",
            "safety_warning": self._get_safety_warning(),
        }

    def _detect_wave_type(self, beat_freq: float) -> str:
        """Detect brainwave type from beat frequency."""
        for wave_type, info in BRAINWAVE_TABLE.items():
            low, high = info["range"]
            if low <= beat_freq <= high:
                return wave_type
        return "custom"

    def _generate_ambient_pad(
        self,
        t: np.ndarray,
        base_freq: float,
        sr: int,
    ) -> np.ndarray:
        """Generate a subtle ambient pad for warmth."""
        pad = np.zeros(len(t))

        # Sub-harmonic drone
        pad += 0.3 * np.sin(2 * np.pi * (base_freq / 4) * t)

        # Slow modulation
        mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t)
        pad += 0.2 * mod * np.sin(2 * np.pi * (base_freq / 2) * t)

        # Very gentle filtered noise
        noise = np.random.randn(len(t)) * 0.05
        # Simple moving average filter
        kernel_size = sr // 100
        if kernel_size > 1:
            kernel = np.ones(kernel_size) / kernel_size
            noise = np.convolve(noise, kernel, mode="same")

        pad += noise

        return pad

    @staticmethod
    def _get_safety_warning() -> str:
        """Return safety disclaimer for binaural beats."""
        return (
            "⚠️ BINAURAL BEAT SAFETY WARNING: "
            "Binaural beats can affect brainwave patterns. "
            "Do NOT use if you have epilepsy, seizure disorders, or are prone to seizures. "
            "Do NOT use while driving or operating heavy machinery. "
            "Consult a healthcare professional before use. "
            "Headphones are REQUIRED for binaural beats to be effective. "
            "Start with short sessions and low volume."
        )
