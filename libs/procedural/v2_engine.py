"""
Svaraloka Music Lab — Next-Generation (10x Advanced) Procedural Soundscape Engine

Generates infinite ambient music. Architecture components:
1. Pad Generator
2. Drone Generator
3. Binaural Generator
4. Nature Generator
5. Texture Generator
6. Rule Engine       (handles harmonic variation every 30s)
7. Context Engine    (handles environmental & biometric influence)
8. Session Manager   (stitches continuous streams in real-time)
9. Audio Mixer       (DSP mixing: EQ, Reverb, Spatial Widening)

Generates audio streaming chunks (e.g., 30s) that crossfade seamlessly.
"""

import os
import uuid
import time
import hashlib
import numpy as np
from typing import Dict, Any, List, Optional, Tuple

# ─── 1. CORE MATH & UTILS ────────────────────────────────

NOTE_FREQUENCIES = {
    'C': 261.63, 'C#': 277.18, 'D': 293.66, 'D#': 311.13,
    'E': 329.63, 'F': 349.23, 'F#': 369.99, 'G': 392.00,
    'G#': 415.30, 'A': 440.00, 'A#': 466.16, 'B': 493.88,
}

class RNGManager:
    """Deterministic random number generator for procedural continuity."""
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

    def advance_seed(self):
        """Advances the internal state uniquely for the next 30s block."""
        self.seed = int(hashlib.md5(str(self.seed + self._step).encode()).hexdigest()[:8], 16)
        self.rng = np.random.RandomState(self.seed)

# ─── 2. MUSIC GENERATORS ─────────────────────────────────

class PadGenerator:
    """Generates slow ambient pad chords using granular/additive synthesis."""
    def __init__(self, rng: RNGManager, sr: int):
        self.rng = rng
        self.sr = sr
        
    def render(self, chord_freqs: List[float], duration: float, complexity: float = 0.5) -> np.ndarray:
        n = int(duration * self.sr)
        t = np.linspace(0, duration, n, endpoint=False)
        out = np.zeros(n)
        
        for freq in chord_freqs:
            # Main oscillator + detuned voices
            v1 = np.sin(2 * np.pi * freq * t)
            v2 = np.sin(2 * np.pi * (freq * 1.005) * t) * 0.8
            v3 = np.sin(2 * np.pi * (freq * 0.995) * t) * 0.8
            
            # Slow filter sweep (LFO)
            lfo_rate = self.rng.uniform(0.02, 0.08)
            filter_env = 0.5 + 0.5 * np.sin(2 * np.pi * lfo_rate * t + self.rng.next() * 2 * np.pi)
            
            # Granular shimmer (harmonics)
            shimmer = np.zeros(n)
            if complexity > 0.4:
                shimmer = np.sin(2 * np.pi * (freq * 2.01) * t) * 0.2
            
            wave = (v1 + v2 + v3 + shimmer) * filter_env
            out += wave / len(chord_freqs)
            
        return out

class DroneGenerator:
    """Foundational drone synthesis using slow-evolving sub-harmonics."""
    def __init__(self, rng: RNGManager, sr: int):
        self.rng = rng
        self.sr = sr
        
    def render(self, root_freq: float, duration: float, texture: float) -> np.ndarray:
        n = int(duration * self.sr)
        t = np.linspace(0, duration, n, endpoint=False)
        out = np.zeros(n)
        
        harmonics = [1.0, 2.0, 3.0, 4.0]
        weights = [1.0, 0.6, 0.3 * texture, 0.1 * texture]
        
        for h, w in zip(harmonics, weights):
            freq = root_freq * h * 0.5  # Sub octave
            lfo = 1.0 + 0.3 * np.sin(2 * np.pi * self.rng.uniform(0.01, 0.05) * t)
            out += w * lfo * np.sin(2 * np.pi * freq * t)
            
        return out / sum(weights)

class BinauralGenerator:
    """Generates brainwave entrainment frequencies."""
    def __init__(self, rng: RNGManager, sr: int):
        self.rng = rng
        self.sr = sr
        
    def render(self, carrier: float, beat: float, duration: float) -> np.ndarray:
        n = int(duration * self.sr)
        t = np.linspace(0, duration, n, endpoint=False)
        
        # Slight drift in beat frequency for natural feel
        drift = 0.2 * np.sin(2 * np.pi * 0.05 * t)
        
        left = np.sin(2 * np.pi * carrier * t)
        right = np.sin(2 * np.pi * (carrier + beat + drift) * t)
        
        return np.column_stack([left, right])

class NatureGenerator:
    """Procedural noise-shaping for nature ambience."""
    def __init__(self, rng: RNGManager, sr: int):
        self.rng = rng
        self.sr = sr
        
    def render(self, ambient_type: str, duration: float, intensity: float) -> np.ndarray:
        n = int(duration * self.sr)
        noise = self.rng.rng.randn(n)
        
        if ambient_type == "rain":
            kernel = np.ones(int(self.sr * 0.0003))
            base = np.convolve(noise, kernel/len(kernel), mode='same') * 0.2
            t = np.linspace(0, duration, n)
            swell = 0.7 + 0.3 * np.sin(2 * np.pi * 0.05 * t)
            return base * swell * intensity
            
        elif ambient_type == "wind":
            kernel = np.ones(int(self.sr * 0.003))
            base = np.convolve(noise, kernel/len(kernel), mode='same') * 0.1
            t = np.linspace(0, duration, n)
            swell = 0.4 + 0.6 * np.sin(2 * np.pi * self.rng.uniform(0.02, 0.08) * t)
            return base * swell * intensity
            
        return np.zeros(n)

# ─── 3. ENGINES ──────────────────────────────────────────

class RuleEngine:
    """
    Music Theory Engine.
    Ensures harmonies modify every 30 seconds and controls dissonance/tension.
    """
    def __init__(self, rng: RNGManager):
        self.rng = rng
        self.current_degree = 1
        # Tension-aware Markov chains
        self.transitions = {
            1: [4, 5, 6, 2],  # Tonic -> Subdominant/Dominant
            2: [5, 4, 6],     # Supertonic -> Dominant
            4: [1, 5, 2],     # Subdominant -> Tonic/Dominant
            5: [1, 6],        # Dominant -> Tonic (Resolution)
            6: [4, 2],        # Submediant -> Subdominant
        }
        
    def step_harmony(self, root_freq: float, scale_type: str) -> List[float]:
        """Evolve the harmony for the next 30-second block."""
        choices = self.transitions.get(self.current_degree, [1, 4])
        self.current_degree = self.rng.choice(choices)
        
        scale = [0, 2, 3, 5, 7, 8, 10] if scale_type == "minor" else [0, 2, 4, 5, 7, 9, 11]
        
        # Build a suspension or 7th chord based on degree
        root_semi = scale[(self.current_degree - 1) % 7]
        third_semi = scale[(self.current_degree + 1) % 7]
        fifth_semi = scale[(self.current_degree + 3) % 7]
        
        chord_semis = [root_semi, third_semi, fifth_semi]
        
        # Add color notes randomly
        if self.rng.next() > 0.5:
            seventh = scale[(self.current_degree + 5) % 7]
            chord_semis.append(seventh)
            
        return [root_freq * (2 ** (s / 12.0)) for s in chord_semis]


class ContextEngine:
    """
    Ingests environment/biometrics and outputs target musical parameters.
    """
    def evaluate_context(self, context_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input: { time: 'night', heart_rate: 85, goal: 'sleep' }
        Output: { scale: 'minor', brainwave: 4.0, complexity: 0.2 }
        """
        # Default meditative state
        params = {
            "scale": "minor",
            "brainwave_target": 6.0,  # Theta
            "complexity": 0.5,
            "binaural_carrier": 200.0,
            "nature_intensity": 0.5,
            "pad_level": 0.8,
            "drone_level": 0.6
        }
        
        goal = context_data.get("goal", "meditation")
        if goal == "sleep" or context_data.get("time") == "night":
            params["brainwave_target"] = 2.0  # Delta
            params["complexity"] = 0.2
            params["nature_intensity"] = 0.8
            params["drone_level"] = 0.8
            params["binaural_carrier"] = 150.0  # Lower carrier is more soothing
            
        elif goal == "focus" or context_data.get("time") == "morning":
            params["scale"] = "major"
            params["brainwave_target"] = 15.0 # Beta
            params["complexity"] = 0.7
            params["pad_level"] = 0.9
            params["drone_level"] = 0.3
            params["nature_intensity"] = 0.3
            
        # Biometric feedback
        hr = context_data.get("heart_rate", 60)
        if hr > 80:
            # High HR -> decrease complexity, deepen brainwave to calm user
            params["complexity"] *= 0.6
            params["brainwave_target"] = max(1.0, params["brainwave_target"] - 2.0)
            
        return params

# ─── 4. DSP AUDIO MIXER ──────────────────────────────────

class AudioMixer:
    """Handles real-time mixing, EQ padding, and 3D spatial widening."""
    def mix(self, pad: np.ndarray, drone: np.ndarray, binaural: np.ndarray, nature: np.ndarray, ctx: Dict) -> np.ndarray:
        # Convert mono signals to stereo
        if pad.ndim == 1: pad = np.column_stack([pad, pad])
        if drone.ndim == 1: drone = np.column_stack([drone, drone])
        if nature.ndim == 1: nature = np.column_stack([nature, nature])
        
        # Spatial Widening (Haas effect) for Pads
        widened_pad = np.zeros_like(pad)
        widened_pad[:, 0] = pad[:, 0]
        delay_samples = 22  # ~0.5ms delay for width
        widened_pad[delay_samples:, 1] = pad[:-delay_samples, 1]
        
        # Sum layers
        mix = (
            widened_pad * ctx.get("pad_level", 0.5) +
            drone * ctx.get("drone_level", 0.5) + 
            nature * ctx.get("nature_intensity", 0.5)
        )
        
        # Mix binaural straight up the middle (critical for brainwave entrainment)
        # Note: binaural is already stereo (diff freq in each ear)
        bin_len = min(len(mix), len(binaural))
        mix[:bin_len] += binaural[:bin_len] * 0.3
        
        # Master Limiter
        peak = np.max(np.abs(mix)) + 1e-10
        if peak > 1.0:
            mix = mix / peak * 0.9
            
        return mix

# ─── 5. SESSION MANAGER (System Coordinator) ─────────────

class SessionManager:
    """
    The orchestrator.
    Generates continuous 30-second blocks. Every 30 seconds, it tells the 
    Rule Engine to create a new harmonic variation, fading seamlessly.
    """
    def __init__(self, root_key: str = "C", ctx_data: Dict = None, sr: int = 44100):
        self.sr = sr
        self.rng = RNGManager()
        self.rule_engine = RuleEngine(self.rng)
        self.context_engine = ContextEngine()
        self.mixer = AudioMixer()
        
        self.root_freq = NOTE_FREQUENCIES.get(root_key, 261.63)
        self.ctx_data = ctx_data or {"goal": "meditation"}
        self.ctx = self.context_engine.evaluate_context(self.ctx_data)
        
        self.generators = {
            "pad": PadGenerator(self.rng, sr),
            "drone": DroneGenerator(self.rng, sr),
            "binaural": BinauralGenerator(self.rng, sr),
            "nature": NatureGenerator(self.rng, sr)
        }
        
        self.block_duration = 30.0 # Harmony changes every 30s
        self.crossfade_dur = 2.0
        
    def generate_next_block(self) -> np.ndarray:
        """Render the next 30-second evolution of the soundscape."""
        self.rng.advance_seed()

        # Update context (if biometrics changed, ctx_data would be updated externally)
        self.ctx = self.context_engine.evaluate_context(self.ctx_data)
        
        # Rule Engine: Get the new chord for this 30s period
        chord_freqs = self.rule_engine.step_harmony(self.root_freq, self.ctx["scale"])
        
        # Render layers
        pad = self.generators["pad"].render(chord_freqs, self.block_duration, self.ctx["complexity"])
        drone = self.generators["drone"].render(self.root_freq, self.block_duration, self.ctx["complexity"])
        binaural = self.generators["binaural"].render(
            self.ctx["binaural_carrier"], self.ctx["brainwave_target"], self.block_duration
        )
        nature = self.generators["nature"].render("wind", self.block_duration, self.ctx["nature_intensity"])
        
        # Mix
        mixed_block = self.mixer.mix(pad, drone, binaural, nature, self.ctx)
        
        # Apply fade-in and fade-out for overlap-add continuous streaming
        fade_samples = int(self.crossfade_dur * self.sr)
        mixed_block[:fade_samples] *= np.linspace(0, 1, fade_samples)[:, np.newaxis]
        mixed_block[-fade_samples:] *= np.linspace(1, 0, fade_samples)[:, np.newaxis]
        
        return mixed_block
        
    def render_stream(self, total_duration_minutes: float, output_file: str = None):
        """Simulates rendering an infinite stream for a set duration."""
        blocks = int((total_duration_minutes * 60) / self.block_duration)
        fade_samples = int(self.crossfade_dur * self.sr)
        
        full_audio = None
        
        for i in range(blocks):
            block = self.generate_next_block()
            
            if full_audio is None:
                full_audio = block
            else:
                # Overlap-add the crossfade regions
                overlap = np.zeros((fade_samples, 2))
                overlap += full_audio[-fade_samples:, :]
                overlap += block[:fade_samples, :]
                
                full_audio = np.vstack([
                    full_audio[:-fade_samples, :],
                    overlap,
                    block[fade_samples:, :]
                ])
                
        if output_file:
            import soundfile as sf
            sf.write(output_file, full_audio, self.sr, subtype='PCM_16')
            
        return full_audio
