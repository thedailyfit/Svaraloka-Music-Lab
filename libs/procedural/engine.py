"""
Svaraloka — Procedural Soundscape Engine

Generates infinite, never-repeating meditation music using rule-based synthesis.
Inspired by Endel, Brain.fm, and Calm.

Architecture:
  Layer 1: Drone Foundation    — slow harmonic drones with LFO evolution
  Layer 2: Ambient Pads        — chord progressions with Markov transitions
  Layer 3: Texture Modulation  — random spectral variation and shimmer
  Layer 4: Nature Sounds       — procedural rain, wind, water, forest
  Layer 5: Binaural Beats      — brainwave entrainment frequencies
  Layer 6: Melodic Fragments   — sparse, generative melodic touches

The engine generates audio in chunks (e.g. 30s) that seamlessly
crossfade, producing an infinite stream of unique meditation music.

Usage:
    engine = ProceduralEngine(seed=42)
    engine.configure(style="meditation", bpm=60, key="C", brainwave="theta")
    audio = engine.generate_chunk(duration=30)
"""

import os
import time
import hashlib
import numpy as np
from typing import Dict, Any, List, Optional, Tuple

try:
    import soundfile as sf
except ImportError:
    sf = None


# ─── Musical Constants ───────────────────────────────────

NOTE_FREQUENCIES = {
    'C': 261.63, 'C#': 277.18, 'D': 293.66, 'D#': 311.13,
    'E': 329.63, 'F': 349.23, 'F#': 369.99, 'G': 392.00,
    'G#': 415.30, 'A': 440.00, 'A#': 466.16, 'B': 493.88,
}

# Chord types as semitone intervals from root
CHORD_TYPES = {
    'major': [0, 4, 7],
    'minor': [0, 3, 7],
    'sus2': [0, 2, 7],
    'sus4': [0, 5, 7],
    'add9': [0, 4, 7, 14],
    'min7': [0, 3, 7, 10],
    'maj7': [0, 4, 7, 11],
    'dim': [0, 3, 6],
    'aug': [0, 4, 8],
    'power': [0, 7],
}

# Markov chain transition probabilities for chord progressions
# Key = current chord degree, Value = {next_degree: probability}
MEDITATION_PROGRESSIONS = {
    1: {1: 0.2, 4: 0.25, 5: 0.2, 6: 0.25, 3: 0.1},
    2: {5: 0.35, 4: 0.25, 1: 0.2, 6: 0.2},
    3: {4: 0.3, 6: 0.3, 1: 0.2, 2: 0.2},
    4: {1: 0.25, 5: 0.25, 6: 0.2, 3: 0.15, 2: 0.15},
    5: {1: 0.3, 6: 0.25, 4: 0.2, 3: 0.15, 2: 0.1},
    6: {4: 0.3, 2: 0.25, 5: 0.2, 1: 0.15, 3: 0.1},
}

# Scale degrees to semitone offsets (natural minor for meditation)
SCALE_MINOR = [0, 2, 3, 5, 7, 8, 10]
SCALE_MAJOR = [0, 2, 4, 5, 7, 9, 11]

BRAINWAVE_FREQUENCIES = {
    'delta': (1.0, 4.0),
    'theta': (4.0, 8.0),
    'alpha': (8.0, 12.0),
    'beta': (12.0, 30.0),
    'gamma': (30.0, 50.0),
}

# Style presets
STYLE_PRESETS = {
    'meditation': {
        'drone_level': 0.25, 'pad_level': 0.30, 'texture_level': 0.10,
        'nature_level': 0.15, 'binaural_level': 0.12, 'melody_level': 0.05,
        'chord_types': ['minor', 'sus2', 'min7', 'sus4'],
        'bpm_range': (45, 70), 'reverb': 0.7, 'brightness': 0.3,
    },
    'sleep': {
        'drone_level': 0.30, 'pad_level': 0.25, 'texture_level': 0.08,
        'nature_level': 0.20, 'binaural_level': 0.15, 'melody_level': 0.02,
        'chord_types': ['sus2', 'power', 'minor'],
        'bpm_range': (35, 55), 'reverb': 0.85, 'brightness': 0.15,
    },
    'focus': {
        'drone_level': 0.20, 'pad_level': 0.25, 'texture_level': 0.15,
        'nature_level': 0.10, 'binaural_level': 0.18, 'melody_level': 0.08,
        'chord_types': ['major', 'sus4', 'add9', 'maj7'],
        'bpm_range': (60, 85), 'reverb': 0.5, 'brightness': 0.45,
    },
    'healing': {
        'drone_level': 0.30, 'pad_level': 0.28, 'texture_level': 0.12,
        'nature_level': 0.12, 'binaural_level': 0.10, 'melody_level': 0.06,
        'chord_types': ['minor', 'sus2', 'min7', 'dim'],
        'bpm_range': (40, 65), 'reverb': 0.75, 'brightness': 0.25,
    },
    'nature': {
        'drone_level': 0.10, 'pad_level': 0.15, 'texture_level': 0.08,
        'nature_level': 0.50, 'binaural_level': 0.08, 'melody_level': 0.03,
        'chord_types': ['sus2', 'power', 'major'],
        'bpm_range': (50, 70), 'reverb': 0.6, 'brightness': 0.35,
    },
    'spiritual': {
        'drone_level': 0.28, 'pad_level': 0.30, 'texture_level': 0.12,
        'nature_level': 0.08, 'binaural_level': 0.12, 'melody_level': 0.08,
        'chord_types': ['sus2', 'sus4', 'min7', 'aug'],
        'bpm_range': (40, 60), 'reverb': 0.8, 'brightness': 0.3,
    },
}


class ProceduralRNG:
    """
    Deterministic random number generator for reproducible but unique sequences.
    Different seed → different music, same seed → same music.
    """

    def __init__(self, seed: int = None):
        self.seed = seed or int(time.time() * 1000) % (2**32)
        self.rng = np.random.RandomState(self.seed)
        self._step = 0

    def next(self) -> float:
        self._step += 1
        return float(self.rng.random())

    def uniform(self, lo: float, hi: float) -> float:
        return lo + self.next() * (hi - lo)

    def choice(self, items: list):
        idx = int(self.next() * len(items)) % len(items)
        return items[idx]

    def weighted_choice(self, items_weights: Dict) -> Any:
        """Choose from dict of {item: weight}."""
        items = list(items_weights.keys())
        weights = np.array(list(items_weights.values()), dtype=float)
        weights /= weights.sum()
        cumulative = np.cumsum(weights)
        r = self.next()
        for i, c in enumerate(cumulative):
            if r <= c:
                return items[i]
        return items[-1]

    def advance_seed(self):
        """Advance to next unique sub-sequence."""
        self.seed = int(hashlib.md5(str(self.seed + self._step).encode()).hexdigest()[:8], 16)
        self.rng = np.random.RandomState(self.seed)


# ─── Layer 1: Drone Foundation ───────────────────────────

class DroneLayer:
    """
    Generates slow-evolving harmonic drones.
    Uses additive synthesis with LFO modulation for organic movement.
    """

    def __init__(self, rng: ProceduralRNG):
        self.rng = rng
        self.harmonics = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        self.harmonic_weights = [1.0, 0.5, 0.3, 0.15, 0.08, 0.04]

    def generate(
        self,
        root_freq: float,
        duration: float,
        sr: int,
        brightness: float = 0.3,
    ) -> np.ndarray:
        """Generate a drone layer at the given root frequency."""
        n_samples = int(duration * sr)
        t = np.linspace(0, duration, n_samples, endpoint=False)
        signal = np.zeros(n_samples)

        for i, (harmonic, weight) in enumerate(zip(self.harmonics, self.harmonic_weights)):
            freq = root_freq * harmonic
            if freq > sr / 2:
                continue

            # Brightness filter: attenuate higher harmonics
            brightness_factor = brightness ** (i * 0.5)
            amp = weight * brightness_factor

            # LFO modulation (unique per harmonic)
            lfo_rate = self.rng.uniform(0.02, 0.15)
            lfo_depth = self.rng.uniform(0.1, 0.4)
            lfo_phase = self.rng.next() * 2 * np.pi
            lfo = 1.0 + lfo_depth * np.sin(2 * np.pi * lfo_rate * t + lfo_phase)

            # Slight detuning for richness
            detune = self.rng.uniform(-0.5, 0.5)
            signal += amp * lfo * np.sin(2 * np.pi * (freq + detune) * t)

        # Slow amplitude envelope (fade in/out over ~3s)
        fade = min(int(3.0 * sr), n_samples // 4)
        signal[:fade] *= np.linspace(0, 1, fade)
        signal[-fade:] *= np.linspace(1, 0, fade)

        # Normalize
        peak = np.max(np.abs(signal)) + 1e-10
        return signal / peak


# ─── Layer 2: Ambient Pads ──────────────────────────────

class PadLayer:
    """
    Generates ambient pad chords with Markov-chain progressions.
    Each chord crossfades into the next for seamless transitions.
    """

    def __init__(self, rng: ProceduralRNG):
        self.rng = rng
        self.current_degree = 1
        self.progression_table = MEDITATION_PROGRESSIONS

    def _next_chord(self, chord_types: List[str]) -> Tuple[int, str]:
        """Get next chord via Markov transition."""
        transitions = self.progression_table.get(self.current_degree, {1: 1.0})
        next_degree = self.rng.weighted_choice(transitions)
        chord_type = self.rng.choice(chord_types)
        self.current_degree = next_degree
        return next_degree, chord_type

    def _degree_to_freq(self, degree: int, root_freq: float, scale: List[int]) -> float:
        """Convert scale degree to frequency."""
        octave = (degree - 1) // 7
        step = (degree - 1) % 7
        semitones = scale[step] + 12 * octave
        return root_freq * (2 ** (semitones / 12.0))

    def generate(
        self,
        root_freq: float,
        duration: float,
        sr: int,
        chord_types: List[str] = None,
        chords_per_chunk: int = 4,
    ) -> np.ndarray:
        """Generate pad layer with slow chord transitions."""
        if chord_types is None:
            chord_types = ['minor', 'sus2', 'min7']

        n_samples = int(duration * sr)
        signal = np.zeros(n_samples)
        chord_duration = duration / chords_per_chunk
        chord_samples = int(chord_duration * sr)
        crossfade = min(int(2.0 * sr), chord_samples // 3)

        for c in range(chords_per_chunk):
            degree, ctype = self._next_chord(chord_types)
            intervals = CHORD_TYPES.get(ctype, [0, 4, 7])

            # Build chord frequencies
            base = self._degree_to_freq(degree, root_freq, SCALE_MINOR)
            # Use lower octave for pads
            base = base / 2

            chord_signal = np.zeros(chord_samples)
            t = np.linspace(0, chord_duration, chord_samples, endpoint=False)

            for interval in intervals:
                freq = base * (2 ** (interval / 12.0))
                if freq > sr / 2:
                    continue

                # Slight detuning for warmth
                detune_l = self.rng.uniform(-0.8, 0.8)
                detune_r = self.rng.uniform(-0.8, 0.8)

                # Slow filter sweep
                filter_lfo = 0.8 + 0.2 * np.sin(2 * np.pi * self.rng.uniform(0.03, 0.1) * t)

                wave = np.sin(2 * np.pi * (freq + detune_l) * t) * filter_lfo
                wave += 0.3 * np.sin(2 * np.pi * (freq + detune_r) * t * 2) * filter_lfo
                chord_signal += wave / len(intervals)

            # Crossfade envelope
            chord_signal[:crossfade] *= np.linspace(0, 1, crossfade)
            chord_signal[-crossfade:] *= np.linspace(1, 0, crossfade)

            # Place in output
            start = c * chord_samples
            end = min(start + chord_samples, n_samples)
            actual = end - start
            signal[start:end] += chord_signal[:actual]

        peak = np.max(np.abs(signal)) + 1e-10
        return signal / peak


# ─── Layer 3: Texture Modulation ─────────────────────────

class TextureLayer:
    """
    Adds random spectral variation, shimmer, and granular texture.
    Creates the feeling of "living" sound that constantly evolves.
    """

    def __init__(self, rng: ProceduralRNG):
        self.rng = rng

    def generate(self, duration: float, sr: int, brightness: float = 0.3) -> np.ndarray:
        """Generate evolving texture layer."""
        n_samples = int(duration * sr)
        signal = np.zeros(n_samples)

        # Shimmer: high-frequency harmonics with random amplitude modulation
        n_partials = int(6 + brightness * 10)
        for i in range(n_partials):
            freq = self.rng.uniform(800, 4000 + brightness * 6000)
            amp = self.rng.uniform(0.01, 0.08) * (1.0 / (i + 1))

            t = np.linspace(0, duration, n_samples, endpoint=False)

            # Random amplitude envelope (grain-like)
            grain_rate = self.rng.uniform(0.05, 0.3)
            grain_phase = self.rng.next() * 2 * np.pi
            env = 0.5 + 0.5 * np.sin(2 * np.pi * grain_rate * t + grain_phase)
            env *= 0.5 + 0.5 * np.sin(2 * np.pi * self.rng.uniform(0.01, 0.08) * t)

            signal += amp * env * np.sin(2 * np.pi * freq * t)

        # Add filtered noise bursts (wind-like texture)
        noise = self.rng.rng.randn(n_samples) * 0.02
        # Simple low-pass via moving average
        kernel_size = max(1, int(sr * 0.002))
        if kernel_size > 1:
            kernel = np.ones(kernel_size) / kernel_size
            noise = np.convolve(noise, kernel, mode='same')

        # Amplitude modulate the noise
        noise_env = 0.5 + 0.5 * np.sin(2 * np.pi * self.rng.uniform(0.02, 0.1) *
                                         np.linspace(0, duration, n_samples))
        signal += noise * noise_env

        # Fade edges
        fade = min(int(2.0 * sr), n_samples // 4)
        signal[:fade] *= np.linspace(0, 1, fade)
        signal[-fade:] *= np.linspace(1, 0, fade)

        peak = np.max(np.abs(signal)) + 1e-10
        return signal / peak


# ─── Layer 4: Nature Sounds ──────────────────────────────

class NatureLayer:
    """
    Procedural nature sound generation.
    Rain, wind, water, forest — all synthesized, never sampled.
    """

    def __init__(self, rng: ProceduralRNG):
        self.rng = rng

    def generate(
        self,
        duration: float,
        sr: int,
        sounds: List[str] = None,
    ) -> np.ndarray:
        """Generate procedural nature sounds."""
        if sounds is None:
            sounds = ['rain', 'wind']

        n_samples = int(duration * sr)
        signal = np.zeros(n_samples)

        if 'rain' in sounds:
            signal += self._rain(n_samples, sr) * 0.4
        if 'wind' in sounds:
            signal += self._wind(n_samples, sr) * 0.3
        if 'water' in sounds:
            signal += self._water(n_samples, sr) * 0.3
        if 'forest' in sounds:
            signal += self._forest(n_samples, sr) * 0.2
        if 'ocean' in sounds:
            signal += self._ocean(n_samples, sr) * 0.4

        # Fade
        fade = min(int(2.0 * sr), n_samples // 4)
        signal[:fade] *= np.linspace(0, 1, fade)
        signal[-fade:] *= np.linspace(1, 0, fade)

        peak = np.max(np.abs(signal)) + 1e-10
        return signal / peak

    def _rain(self, n: int, sr: int) -> np.ndarray:
        """Procedural rain using filtered noise + droplet impulses."""
        # Base: filtered white noise
        noise = self.rng.rng.randn(n)
        # Band-pass around 2-8kHz
        kernel_size = max(1, int(sr * 0.0003))
        if kernel_size > 1:
            kernel = np.ones(kernel_size) / kernel_size
            noise = np.convolve(noise, kernel, mode='same')

        # Intensity variation
        t = np.linspace(0, n / sr, n)
        intensity = 0.6 + 0.4 * np.sin(2 * np.pi * self.rng.uniform(0.01, 0.05) * t +
                                         self.rng.next() * 2 * np.pi)
        rain = noise * intensity * 0.15

        # Random droplet impacts
        n_drops = int(n / sr * self.rng.uniform(5, 20))
        for _ in range(n_drops):
            pos = int(self.rng.next() * (n - sr // 10))
            freq = self.rng.uniform(2000, 6000)
            dur_samples = int(self.rng.uniform(0.01, 0.05) * sr)
            if pos + dur_samples > n:
                continue
            t_drop = np.linspace(0, dur_samples / sr, dur_samples)
            drop = np.sin(2 * np.pi * freq * t_drop) * np.exp(-t_drop * 80) * 0.1
            rain[pos:pos + dur_samples] += drop

        return rain

    def _wind(self, n: int, sr: int) -> np.ndarray:
        """Procedural wind using modulated filtered noise."""
        noise = self.rng.rng.randn(n)
        # Heavy low-pass
        kernel_size = max(1, int(sr * 0.003))
        kernel = np.ones(kernel_size) / kernel_size
        wind = np.convolve(noise, kernel, mode='same')

        # Slow amplitude swells
        t = np.linspace(0, n / sr, n)
        swell_rate = self.rng.uniform(0.03, 0.12)
        swell = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi * swell_rate * t +
                                                    self.rng.next() * 2 * np.pi))
        # Second modulation layer
        swell2_rate = self.rng.uniform(0.005, 0.03)
        swell *= 0.5 + 0.5 * np.sin(2 * np.pi * swell2_rate * t + self.rng.next() * np.pi)

        return wind * swell * 0.2

    def _water(self, n: int, sr: int) -> np.ndarray:
        """Procedural stream/river using filtered noise + bubbles."""
        noise = self.rng.rng.randn(n)
        kernel_size = max(1, int(sr * 0.001))
        kernel = np.ones(kernel_size) / kernel_size
        water = np.convolve(noise, kernel, mode='same') * 0.1

        # Bubble sounds
        n_bubbles = int(n / sr * self.rng.uniform(3, 12))
        for _ in range(n_bubbles):
            pos = int(self.rng.next() * (n - sr // 5))
            freq = self.rng.uniform(300, 1200)
            dur_s = int(self.rng.uniform(0.02, 0.1) * sr)
            if pos + dur_s > n:
                continue
            t_b = np.linspace(0, dur_s / sr, dur_s)
            # Chirp (frequency rises)
            chirp = np.sin(2 * np.pi * (freq + 400 * t_b / t_b[-1]) * t_b)
            chirp *= np.exp(-t_b * 40) * 0.08
            water[pos:pos + dur_s] += chirp

        return water

    def _forest(self, n: int, sr: int) -> np.ndarray:
        """Procedural forest: soft rustling + occasional bird chirps."""
        # Rustling leaves
        noise = self.rng.rng.randn(n) * 0.03
        kernel_size = max(1, int(sr * 0.0008))
        kernel = np.ones(kernel_size) / kernel_size
        rustle = np.convolve(noise, kernel, mode='same')

        # Random amplitude variation
        t = np.linspace(0, n / sr, n)
        rustle *= 0.3 + 0.7 * np.abs(np.sin(2 * np.pi * self.rng.uniform(0.1, 0.4) * t))

        # Bird chirps
        n_birds = int(n / sr * self.rng.uniform(0.5, 3))
        for _ in range(n_birds):
            pos = int(self.rng.next() * (n - sr))
            freq = self.rng.uniform(2000, 5000)
            n_notes = int(self.rng.uniform(2, 6))
            for note in range(n_notes):
                note_pos = pos + int(note * self.rng.uniform(0.05, 0.15) * sr)
                dur_s = int(self.rng.uniform(0.03, 0.08) * sr)
                if note_pos + dur_s > n:
                    break
                t_n = np.linspace(0, dur_s / sr, dur_s)
                chirp = np.sin(2 * np.pi * freq * (1 + 0.3 * t_n / t_n[-1]) * t_n)
                chirp *= np.exp(-t_n * 50) * 0.05
                rustle[note_pos:note_pos + dur_s] += chirp
                freq *= self.rng.uniform(0.9, 1.3)

        return rustle

    def _ocean(self, n: int, sr: int) -> np.ndarray:
        """Procedural ocean waves."""
        noise = self.rng.rng.randn(n)
        # Heavy filtering
        kernel_size = max(1, int(sr * 0.005))
        kernel = np.ones(kernel_size) / kernel_size
        ocean = np.convolve(noise, kernel, mode='same')

        # Wave cycles
        t = np.linspace(0, n / sr, n)
        wave_period = self.rng.uniform(6, 12)
        wave_env = 0.3 + 0.7 * (0.5 + 0.5 * np.sin(2 * np.pi / wave_period * t)) ** 2

        # Sub-wave variation
        sub_period = self.rng.uniform(15, 30)
        wave_env *= 0.5 + 0.5 * np.sin(2 * np.pi / sub_period * t + self.rng.next() * np.pi)

        return ocean * wave_env * 0.25


# ─── Layer 5: Binaural Beats ────────────────────────────

class BinauralLayer:
    """
    Generates binaural beat frequencies for brainwave entrainment.
    Creates a stereo signal with slightly different frequencies per ear.
    """

    def __init__(self, rng: ProceduralRNG):
        self.rng = rng

    def generate(
        self,
        carrier_freq: float,
        brainwave: str,
        duration: float,
        sr: int,
    ) -> np.ndarray:
        """Generate binaural beat as stereo signal (2 channels)."""
        n_samples = int(duration * sr)
        t = np.linspace(0, duration, n_samples, endpoint=False)

        freq_range = BRAINWAVE_FREQUENCIES.get(brainwave, (4.0, 8.0))
        beat_freq = self.rng.uniform(freq_range[0], freq_range[1])

        # Slowly drift the beat frequency for organic feel
        drift_rate = self.rng.uniform(0.01, 0.05)
        drift_depth = self.rng.uniform(0.2, 0.8)
        drift = drift_depth * np.sin(2 * np.pi * drift_rate * t)

        freq_left = carrier_freq
        freq_right = carrier_freq + beat_freq + drift

        left = np.sin(2 * np.pi * freq_left * t) * 0.7
        right = np.sin(2 * np.pi * freq_right * t) * 0.7

        # Fade
        fade = min(int(2.0 * sr), n_samples // 4)
        left[:fade] *= np.linspace(0, 1, fade)
        left[-fade:] *= np.linspace(1, 0, fade)
        right[:fade] *= np.linspace(0, 1, fade)
        right[-fade:] *= np.linspace(1, 0, fade)

        return np.column_stack([left, right])


# ─── Layer 6: Melodic Fragments ─────────────────────────

class MelodyLayer:
    """
    Sparse, generative melodic touches.
    Occasional bell-like tones, singing bowl artifacts, etc.
    """

    def __init__(self, rng: ProceduralRNG):
        self.rng = rng

    def generate(
        self,
        root_freq: float,
        duration: float,
        sr: int,
        density: float = 0.3,
    ) -> np.ndarray:
        """Generate sparse melodic fragments."""
        n_samples = int(duration * sr)
        signal = np.zeros(n_samples)

        # Number of melodic events
        n_events = max(1, int(duration * density * self.rng.uniform(0.5, 1.5)))

        scale = SCALE_MINOR
        for _ in range(n_events):
            # Random position
            pos = int(self.rng.next() * (n_samples - sr * 2))
            if pos < 0:
                pos = 0

            # Random scale degree
            degree = int(self.rng.next() * len(scale))
            semitones = scale[degree]
            octave = int(self.rng.uniform(0, 2))
            freq = root_freq * (2 ** ((semitones + 12 * octave) / 12.0))

            # Bell-like tone (sine + harmonics with exponential decay)
            note_dur = self.rng.uniform(1.5, 4.0)
            n_note = min(int(note_dur * sr), n_samples - pos)
            t = np.linspace(0, note_dur, n_note, endpoint=False)

            tone = np.sin(2 * np.pi * freq * t) * np.exp(-t * self.rng.uniform(0.5, 2.0))
            # Add harmonic
            tone += 0.3 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * self.rng.uniform(1.0, 3.0))
            tone += 0.1 * np.sin(2 * np.pi * freq * 3 * t) * np.exp(-t * self.rng.uniform(2.0, 5.0))

            signal[pos:pos + n_note] += tone * self.rng.uniform(0.05, 0.15)

        peak = np.max(np.abs(signal)) + 1e-10
        return signal / peak


# ─── Master Engine ───────────────────────────────────────

class ProceduralEngine:
    """
    Master procedural soundscape engine.

    Combines all layers into an infinite, never-repeating stream of
    meditation music. Each chunk is unique due to:
      - Markov chord progressions
      - Random LFO rates and phases
      - Procedural nature sounds with stochastic events
      - Drifting binaural frequencies
      - Seed advancement between chunks
    """

    def __init__(self, seed: int = None, sr: int = 44100):
        self.sr = sr
        self.rng = ProceduralRNG(seed)
        self.chunk_counter = 0

        # Sub-engines
        self.drone = DroneLayer(self.rng)
        self.pad = PadLayer(self.rng)
        self.texture = TextureLayer(self.rng)
        self.nature = NatureLayer(self.rng)
        self.binaural = BinauralLayer(self.rng)
        self.melody = MelodyLayer(self.rng)

        # Default configuration
        self.config = dict(STYLE_PRESETS['meditation'])
        self.root_key = 'C'
        self.root_freq = NOTE_FREQUENCIES.get('C', 261.63)
        self.brainwave = 'theta'
        self.nature_sounds = ['rain', 'wind']
        self.carrier_freq = 200.0

    def configure(
        self,
        style: str = None,
        key: str = None,
        brainwave: str = None,
        bpm: int = None,
        nature_sounds: List[str] = None,
        carrier_freq: float = None,
        **overrides,
    ):
        """Configure the engine."""
        if style and style in STYLE_PRESETS:
            self.config = dict(STYLE_PRESETS[style])
        if key and key in NOTE_FREQUENCIES:
            self.root_key = key
            self.root_freq = NOTE_FREQUENCIES[key]
        if brainwave:
            self.brainwave = brainwave
        if bpm:
            self.config['bpm'] = bpm
        if nature_sounds:
            self.nature_sounds = nature_sounds
        if carrier_freq:
            self.carrier_freq = carrier_freq
        self.config.update(overrides)

    def generate_chunk(self, duration: float = 30.0) -> np.ndarray:
        """
        Generate a single chunk of procedural audio.
        Each call produces unique, non-repeating content.

        Returns: numpy array of shape (n_samples, 2) — stereo audio.
        """
        n_samples = int(duration * self.sr)
        self.chunk_counter += 1

        # Advance RNG seed for uniqueness
        self.rng.advance_seed()

        # Use a lower octave for root
        root = self.root_freq / 2

        # Generate each layer
        layers = {}

        # Layer 1: Drone (mono → stereo)
        drone = self.drone.generate(root, duration, self.sr, self.config.get('brightness', 0.3))
        layers['drone'] = drone * self.config.get('drone_level', 0.25)

        # Layer 2: Pads (mono → stereo)
        pads = self.pad.generate(
            root, duration, self.sr,
            chord_types=self.config.get('chord_types', ['minor', 'sus2']),
        )
        layers['pads'] = pads * self.config.get('pad_level', 0.30)

        # Layer 3: Texture
        texture = self.texture.generate(duration, self.sr, self.config.get('brightness', 0.3))
        layers['texture'] = texture * self.config.get('texture_level', 0.10)

        # Layer 4: Nature
        nature = self.nature.generate(duration, self.sr, self.nature_sounds)
        layers['nature'] = nature * self.config.get('nature_level', 0.15)

        # Layer 5: Binaural (stereo)
        binaural = self.binaural.generate(
            self.carrier_freq, self.brainwave, duration, self.sr,
        )
        binaural_level = self.config.get('binaural_level', 0.12)

        # Layer 6: Melody
        melody = self.melody.generate(root * 2, duration, self.sr, self.config.get('melody_level', 0.05))
        layers['melody'] = melody * self.config.get('melody_level', 0.05)

        # Mix mono layers to stereo with slight panning variation
        stereo = np.zeros((n_samples, 2))

        for name, mono in layers.items():
            if len(mono) < n_samples:
                mono = np.pad(mono, (0, n_samples - len(mono)))
            elif len(mono) > n_samples:
                mono = mono[:n_samples]

            # Slight random panning per layer
            pan = self.rng.uniform(0.35, 0.65)
            stereo[:, 0] += mono * (1 - pan)
            stereo[:, 1] += mono * pan

        # Add binaural (already stereo)
        bin_samples = min(n_samples, binaural.shape[0])
        stereo[:bin_samples, :] += binaural[:bin_samples, :] * binaural_level

        # Apply reverb-like effect (simple delay feedback)
        reverb_amount = self.config.get('reverb', 0.5)
        if reverb_amount > 0:
            delay_samples = int(0.05 * self.sr)
            for ch in range(2):
                delayed = np.zeros(n_samples)
                delayed[delay_samples:] = stereo[:-delay_samples, ch] * reverb_amount * 0.3
                stereo[:, ch] += delayed

        # Master normalization
        peak = np.max(np.abs(stereo)) + 1e-10
        stereo = stereo / peak * 0.85

        return stereo

    def generate_session(
        self,
        total_duration: float = 300.0,
        chunk_duration: float = 30.0,
        output_path: str = None,
    ) -> Dict[str, Any]:
        """
        Generate a complete meditation session by stitching chunks.
        Chunks crossfade for seamless playback.
        """
        n_chunks = max(1, int(total_duration / chunk_duration))
        crossfade_samples = int(2.0 * self.sr)

        full_audio = None

        for i in range(n_chunks):
            chunk = self.generate_chunk(chunk_duration)

            if full_audio is None:
                full_audio = chunk
            else:
                # Crossfade
                full_audio[-crossfade_samples:, :] *= np.linspace(1, 0, crossfade_samples)[:, np.newaxis]
                chunk[:crossfade_samples, :] *= np.linspace(0, 1, crossfade_samples)[:, np.newaxis]

                # Overlap-add
                overlap = np.zeros((crossfade_samples, 2))
                overlap += full_audio[-crossfade_samples:, :]
                overlap += chunk[:crossfade_samples, :]

                full_audio = np.vstack([
                    full_audio[:-crossfade_samples, :],
                    overlap,
                    chunk[crossfade_samples:, :],
                ])

        result = {
            "duration": len(full_audio) / self.sr,
            "sample_rate": self.sr,
            "chunks": n_chunks,
            "style": self.root_key,
            "brainwave": self.brainwave,
            "seed": self.rng.seed,
        }

        if output_path and sf:
            os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
            sf.write(output_path, full_audio, self.sr, subtype='PCM_16')
            result["file_path"] = output_path

        return result

    def get_state(self) -> Dict[str, Any]:
        """Get current engine state for debugging/monitoring."""
        return {
            "chunk_counter": self.chunk_counter,
            "seed": self.rng.seed,
            "root_key": self.root_key,
            "brainwave": self.brainwave,
            "nature_sounds": self.nature_sounds,
            "config": self.config,
            "current_chord_degree": self.pad.current_degree,
        }
