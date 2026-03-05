"""
Fallback music generator using DSP synthesis.
Generates meditation music using sine waves, filtered noise, and pads
when MusicGen/GPU is unavailable.
"""

import os
import uuid
import numpy as np
from typing import Dict, Any, List, Optional
from scipy.io import wavfile
from scipy.signal import butter, lfilter


# Meditation-appropriate frequency presets (Hz)
FREQUENCY_PRESETS = {
    "om": 136.1,
    "root_chakra": 256,
    "sacral_chakra": 288,
    "solar_chakra": 320,
    "heart_chakra": 341.3,
    "throat_chakra": 384,
    "third_eye_chakra": 426.7,
    "crown_chakra": 480,
    "earth": 7.83,        # Schumann resonance
    "healing": 528,        # Solfeggio healing
    "calm_pad": 220,
    "deep_drone": 55,
}

# Keywords to detect from prompts
PROMPT_KEYWORDS = {
    "calm":         {"freqs": [220, 330, 440],          "noise": 0.02, "pad": True},
    "ambient":      {"freqs": [110, 220, 330],          "noise": 0.03, "pad": True},
    "meditation":   {"freqs": [136.1, 272.2, 408.3],    "noise": 0.01, "pad": True},
    "healing":      {"freqs": [528, 396, 639],          "noise": 0.01, "pad": True},
    "chakra":       {"freqs": [256, 341.3, 480],        "noise": 0.01, "pad": True},
    "theta":        {"freqs": [200, 206],               "noise": 0.01, "binaural": True},
    "alpha":        {"freqs": [200, 210],               "noise": 0.01, "binaural": True},
    "delta":        {"freqs": [200, 202],               "noise": 0.01, "binaural": True},
    "beta":         {"freqs": [200, 220],               "noise": 0.01, "binaural": True},
    "rain":         {"freqs": [110],                    "noise": 0.15, "pad": False},
    "ocean":        {"freqs": [55, 110],                "noise": 0.10, "pad": True},
    "nature":       {"freqs": [220, 440],               "noise": 0.08, "pad": True},
    "focus":        {"freqs": [200, 214],               "noise": 0.02, "binaural": True},
    "sleep":        {"freqs": [100, 150],               "noise": 0.02, "pad": True},
    "deep":         {"freqs": [55, 110, 165],           "noise": 0.01, "pad": True},
    "soft":         {"freqs": [220, 277, 330],          "noise": 0.01, "pad": True},
    "drone":        {"freqs": [55, 110],                "noise": 0.02, "pad": True},
    "motivational": {"freqs": [261.6, 329.6, 392],      "noise": 0.02, "pad": True},
}

# Style → parameter overrides
STYLE_OVERRIDES = {
    "ambient":     {"freqs": [110, 165, 220, 330],  "noise": 0.04, "pad": True},
    "meditation":  {"freqs": [136.1, 272.2],         "noise": 0.01, "pad": True},
    "healing":     {"freqs": [528, 396, 639],        "noise": 0.01, "pad": True},
    "chakra":      {"freqs": [256, 341.3, 480],      "noise": 0.01, "pad": True},
    "nature":      {"freqs": [220, 440],             "noise": 0.10, "pad": True},
    "drone":       {"freqs": [55, 82.5, 110],        "noise": 0.02, "pad": True},
    "sleep":       {"freqs": [100, 150, 200],        "noise": 0.02, "pad": True},
    "focus":       {"freqs": [200, 214],             "noise": 0.02, "binaural": True},
    "motivational":{"freqs": [261.6, 329.6, 392],   "noise": 0.02, "pad": True},
}


class FallbackGenerator:
    """
    Generates synthetic meditation music using DSP techniques.

    Combines sine waves, filtered noise, slow amplitude modulation,
    and stereo effects to create meditation-appropriate audio.
    """

    def __init__(self, output_dir: str = "./output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate(
        self,
        prompt: str,
        duration: int = 30,
        sr: int = 22050,
        base_frequency: Optional[float] = None,
        style: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate meditation music from a text prompt.

        Args:
            prompt: Text description.
            duration: Duration in seconds.
            sr: Sample rate.
            base_frequency: Optional fundamental frequency (Hz).
            style: Optional style preset name.

        Returns:
            Generation result dictionary.
        """
        params = self._parse_prompt(prompt, base_frequency, style)
        audio = self._synthesize(params, duration, sr)

        # Save file
        file_id = str(uuid.uuid4())[:8]
        filename = f"generated_{file_id}.wav"
        file_path = os.path.join(self.output_dir, filename)

        # Normalize and convert to int16 for WAV
        peak = np.max(np.abs(audio)) + 1e-10
        audio_normalized = audio / peak * 0.85
        audio_int16 = (audio_normalized * 32767).astype(np.int16)
        wavfile.write(file_path, sr, audio_int16)

        # Classify moods based on params
        mood_tags = self._classify_mood(params)

        return {
            "file_path": file_path,
            "filename": filename,
            "duration": duration,
            "sample_rate": sr,
            "prompt": prompt,
            "method": "fallback_synthesis",
            "category": "meditation",
            "mood_tags": mood_tags,
            "bpm": 0,
            "dominant_frequency": params["frequencies"][0] if params["frequencies"] else 0,
            "params": params,
        }

    def _parse_prompt(
        self,
        prompt: str,
        base_frequency: Optional[float] = None,
        style: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Parse prompt + style + frequency into generation parameters."""
        prompt_lower = prompt.lower()
        freqs = set()
        noise_level = 0.02
        use_pad = True
        use_binaural = False

        # 1. Apply style override if specified
        if style and style.lower() in STYLE_OVERRIDES:
            cfg = STYLE_OVERRIDES[style.lower()]
            freqs.update(cfg["freqs"])
            noise_level = cfg.get("noise", noise_level)
            use_pad = cfg.get("pad", True)
            use_binaural = cfg.get("binaural", False)

        # 2. Match keywords from prompt
        for keyword, config in PROMPT_KEYWORDS.items():
            if keyword in prompt_lower:
                freqs.update(config["freqs"])
                noise_level = max(noise_level, config["noise"])
                if config.get("binaural"):
                    use_binaural = True
                if not config.get("pad", True):
                    use_pad = False

        # 3. If user specified a base frequency, centre around it
        if base_frequency and base_frequency > 0:
            # Build harmonic series from the base frequency
            harmonics = [
                base_frequency,
                base_frequency * 1.5,    # perfect fifth
                base_frequency * 2,      # octave
            ]
            # If no other freqs matched, use only harmonics
            if not freqs:
                freqs = set(harmonics)
            else:
                # Merge: replace the lowest freq with the user's base
                freqs = set(harmonics) | freqs

        # 4. Default if nothing matched
        if not freqs:
            freqs = {220, 330, 440}
            use_pad = True

        return {
            "frequencies": sorted(freqs),
            "noise_level": noise_level,
            "use_pad": use_pad,
            "use_binaural": use_binaural,
        }

    # ── Mood classification ──────────────────────────────

    @staticmethod
    def _classify_mood(params: Dict[str, Any]) -> List[str]:
        """Classify mood tags from synthesis parameters."""
        tags = []
        freqs = params.get("frequencies", [])
        base = freqs[0] if freqs else 220

        if base < 100:
            tags.append("deep")
        if base < 200:
            tags.append("calm")
        if params.get("use_binaural"):
            tags.append("focus")
        if params.get("noise_level", 0) > 0.06:
            tags.append("nature")
        if params.get("use_pad"):
            tags.append("meditative")
        if 396 in freqs or 528 in freqs or 639 in freqs:
            tags.append("healing")
        if 136.1 in freqs:
            tags.append("om")

        return tags if tags else ["ambient"]

    # ── Synthesis engine ─────────────────────────────────

    def _synthesize(
        self,
        params: Dict[str, Any],
        duration: int,
        sr: int,
    ) -> np.ndarray:
        """Synthesize audio from parameters."""
        n_samples = duration * sr
        t = np.linspace(0, duration, n_samples, endpoint=False)
        audio = np.zeros(n_samples)

        freqs = params["frequencies"]
        noise_level = params["noise_level"]

        # Generate sine wave layers with slow amplitude modulation
        for i, freq in enumerate(freqs):
            mod_freq = 0.05 + i * 0.01  # Very slow breathing-like rhythm
            amplitude = 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * mod_freq * t))
            tone = amplitude * np.sin(2 * np.pi * freq * t)
            audio += tone

        # Add pad (warm filtered harmonics)
        if params.get("use_pad"):
            audio += self._generate_pad(t, freqs[0] if freqs else 220, sr)

        # Add filtered noise (nature-like ambience)
        if noise_level > 0:
            noise = self._generate_filtered_noise(n_samples, sr, noise_level)
            audio += noise

        # Fade in/out (3 seconds or 25% of duration, whichever is shorter)
        fade_samples = min(sr * 3, n_samples // 4)
        fade_in = np.linspace(0, 1, fade_samples)
        fade_out = np.linspace(1, 0, fade_samples)
        audio[:fade_samples] *= fade_in
        audio[-fade_samples:] *= fade_out

        return audio

    def _generate_pad(
        self,
        t: np.ndarray,
        base_freq: float,
        sr: int,
    ) -> np.ndarray:
        """Generate a warm pad sound."""
        pad = np.zeros(len(t))

        # Multiple detuned oscillators for warmth
        detune = [0.99, 1.0, 1.01, 1.005, 0.995]
        for d in detune:
            freq = base_freq * d * 0.5  # One octave lower
            mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.03 * t)
            pad += 0.1 * mod * np.sin(2 * np.pi * freq * t)

        # Low-pass filter the pad
        pad = self._lowpass_filter(pad, cutoff=800, sr=sr)

        return pad

    def _generate_filtered_noise(
        self,
        n_samples: int,
        sr: int,
        level: float,
    ) -> np.ndarray:
        """Generate band-limited filtered noise."""
        noise = np.random.randn(n_samples) * level

        # Band-pass filter to simulate natural ambience
        noise = self._lowpass_filter(noise, cutoff=2000, sr=sr)

        # Slow amplitude modulation for organic feel
        t = np.linspace(0, n_samples / sr, n_samples, endpoint=False)
        mod = 0.5 + 0.5 * np.sin(
            2 * np.pi * 0.08 * t + np.random.random() * 2 * np.pi
        )
        noise *= mod

        return noise

    @staticmethod
    def _lowpass_filter(
        data: np.ndarray,
        cutoff: float,
        sr: int,
        order: int = 4,
    ) -> np.ndarray:
        """Apply a low-pass Butterworth filter."""
        nyq = sr / 2
        normalized_cutoff = min(cutoff / nyq, 0.99)
        b, a = butter(order, normalized_cutoff, btype="low")
        return lfilter(b, a, data).astype(np.float64)
