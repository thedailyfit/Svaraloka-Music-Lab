"""
Svaraloka — AI Engine 6+: Real-Time Adaptive Music Controller

Adjusts music parameters in real-time based on biometric inputs.

Inputs: heart rate, breathing rate, EEG bands, time of day
Output: parameter adjustments for music generation / playback

This is the brain that connects the biometric sensors (EEG, HR)
to the music generation and playback engines.
"""

import time
import math
import numpy as np
from typing import Dict, Any, List, Optional
from datetime import datetime


# ─── Biometric Targets ───────────────────────────────────

MEDITATION_TARGETS = {
    "deep_sleep": {
        "target_hr": 55,
        "target_breathing": 4,
        "target_brainwave": "delta",
        "bpm_range": (40, 60),
        "energy_range": (0.05, 0.15),
        "freq_range": (1, 4),
    },
    "meditation": {
        "target_hr": 60,
        "target_breathing": 6,
        "target_brainwave": "theta",
        "bpm_range": (50, 70),
        "energy_range": (0.1, 0.25),
        "freq_range": (4, 8),
    },
    "relaxation": {
        "target_hr": 65,
        "target_breathing": 8,
        "target_brainwave": "alpha",
        "bpm_range": (60, 85),
        "energy_range": (0.15, 0.35),
        "freq_range": (8, 12),
    },
    "focus": {
        "target_hr": 70,
        "target_breathing": 10,
        "target_brainwave": "beta",
        "bpm_range": (70, 100),
        "energy_range": (0.2, 0.45),
        "freq_range": (12, 30),
    },
    "awakening": {
        "target_hr": 75,
        "target_breathing": 12,
        "target_brainwave": "alpha",
        "bpm_range": (80, 110),
        "energy_range": (0.3, 0.5),
        "freq_range": (8, 12),
    },
}


class BiometricState:
    """Holds current biometric readings."""

    def __init__(self):
        self.heart_rate: float = 70
        self.breathing_rate: float = 12
        self.hrv: float = 50
        self.eeg_bands: Dict[str, float] = {
            "delta": 0.2, "theta": 0.2,
            "alpha": 0.3, "beta": 0.2, "gamma": 0.1,
        }
        self.skin_conductance: float = 5.0
        self.timestamp: float = time.time()

    def update(self, **kwargs):
        for k, v in kwargs.items():
            if hasattr(self, k):
                setattr(self, k, v)
        self.timestamp = time.time()

    @property
    def dominant_brainwave(self) -> str:
        return max(self.eeg_bands, key=self.eeg_bands.get)

    @property
    def stress_level(self) -> float:
        """Estimate stress (0-1) from biometrics."""
        hr_stress = max(0, (self.heart_rate - 70) / 50)
        hrv_stress = max(0, 1 - self.hrv / 100)
        beta_stress = self.eeg_bands.get("beta", 0.2) / 0.5
        gsr_stress = max(0, (self.skin_conductance - 3) / 10)
        return min(1, 0.3 * hr_stress + 0.25 * hrv_stress + 0.25 * beta_stress + 0.2 * gsr_stress)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "heart_rate": self.heart_rate,
            "breathing_rate": self.breathing_rate,
            "hrv": self.hrv,
            "eeg_bands": self.eeg_bands,
            "dominant_brainwave": self.dominant_brainwave,
            "stress_level": round(self.stress_level, 3),
            "skin_conductance": self.skin_conductance,
        }


class MusicParameters:
    """Adjustable music parameters for real-time tweaking."""

    def __init__(self):
        self.bpm: float = 60
        self.energy: float = 0.2
        self.binaural_freq: float = 6.0
        self.spatial_movement: float = 0.3
        self.reverb_amount: float = 0.5
        self.low_freq_boost: float = 0.3
        self.nature_volume: float = 0.2
        self.pad_brightness: float = 0.3
        self.volume: float = 0.7

    def to_dict(self) -> Dict[str, Any]:
        return {k: round(v, 3) for k, v in self.__dict__.items()}

    def apply_adjustments(self, adjustments: Dict[str, float]):
        """Apply smooth parameter adjustments."""
        for k, target in adjustments.items():
            if hasattr(self, k):
                current = getattr(self, k)
                # Smooth interpolation (10% per step)
                new_val = current + 0.1 * (target - current)
                setattr(self, k, max(0, min(1 if k != "bpm" and k != "binaural_freq" else 200, new_val)))


class AdaptiveController:
    """
    Real-time adaptive music controller.

    Flow:
      1. Receive biometric data
      2. Compare to target state
      3. Compute parameter adjustments
      4. Apply smooth transitions
      5. Return new music parameters
    """

    def __init__(self, goal: str = "meditation"):
        self.goal = goal
        self.target = MEDITATION_TARGETS.get(goal, MEDITATION_TARGETS["meditation"])
        self.biometrics = BiometricState()
        self.params = MusicParameters()
        self.history: List[Dict[str, Any]] = []
        self._step = 0

    def set_goal(self, goal: str):
        """Change the meditation goal."""
        self.goal = goal
        self.target = MEDITATION_TARGETS.get(goal, MEDITATION_TARGETS["meditation"])

    def update_biometrics(self, **kwargs) -> Dict[str, Any]:
        """
        Feed new biometric data and get adjusted music parameters.

        Args: heart_rate, breathing_rate, hrv, eeg_bands, skin_conductance

        Returns: Dict with adjusted music params and transition instructions.
        """
        self.biometrics.update(**kwargs)
        adjustments = self._compute_adjustments()
        self.params.apply_adjustments(adjustments)
        self._step += 1

        result = {
            "step": self._step,
            "goal": self.goal,
            "biometrics": self.biometrics.to_dict(),
            "music_params": self.params.to_dict(),
            "adjustments": adjustments,
            "instructions": self._generate_instructions(),
        }

        # Keep history (last 100 steps)
        self.history.append(result)
        if len(self.history) > 100:
            self.history = self.history[-100:]

        return result

    def _compute_adjustments(self) -> Dict[str, float]:
        """Compute music parameter adjustments based on biometric delta."""
        adjustments = {}

        # Heart rate → BPM adjustment
        hr = self.biometrics.heart_rate
        target_hr = self.target["target_hr"]
        hr_delta = (hr - target_hr) / target_hr

        bpm_lo, bpm_hi = self.target["bpm_range"]
        target_bpm = bpm_lo + (bpm_hi - bpm_lo) * 0.3  # Aim for lower end
        if hr > target_hr:
            # Heart rate too high → slow music down
            adjustments["bpm"] = max(bpm_lo, target_bpm - hr_delta * 20)
            adjustments["energy"] = max(self.target["energy_range"][0], 0.15 - hr_delta * 0.2)
        else:
            adjustments["bpm"] = target_bpm
            adjustments["energy"] = (self.target["energy_range"][0] + self.target["energy_range"][1]) / 2

        # Breathing → nature volume + reverb
        br = self.biometrics.breathing_rate
        target_br = self.target["target_breathing"]
        br_ratio = br / max(target_br, 1)

        if br_ratio > 1.2:
            # Breathing too fast → more nature sounds to calm
            adjustments["nature_volume"] = min(0.6, 0.2 + (br_ratio - 1) * 0.3)
            adjustments["reverb_amount"] = min(0.8, 0.5 + (br_ratio - 1) * 0.2)
        else:
            adjustments["nature_volume"] = 0.15
            adjustments["reverb_amount"] = 0.4

        # EEG → binaural frequency + pad brightness
        dominant = self.biometrics.dominant_brainwave
        target_wave = self.target["target_brainwave"]
        freq_lo, freq_hi = self.target["freq_range"]
        target_binaural = (freq_lo + freq_hi) / 2

        if dominant != target_wave:
            # Not at target brainwave → strengthen binaural entrainment
            adjustments["binaural_freq"] = target_binaural
            adjustments["low_freq_boost"] = 0.5
        else:
            # At target → gentle maintenance
            adjustments["binaural_freq"] = target_binaural
            adjustments["low_freq_boost"] = 0.3

        # Stress → spatial + brightness
        stress = self.biometrics.stress_level
        if stress > 0.6:
            adjustments["spatial_movement"] = max(0.1, 0.5 - stress * 0.4)
            adjustments["pad_brightness"] = max(0.1, 0.4 - stress * 0.3)
        else:
            adjustments["spatial_movement"] = 0.3
            adjustments["pad_brightness"] = 0.3

        return {k: round(v, 3) for k, v in adjustments.items()}

    def _generate_instructions(self) -> List[str]:
        """Generate human-readable transition instructions."""
        instructions = []
        stress = self.biometrics.stress_level

        if self.biometrics.heart_rate > self.target["target_hr"] * 1.15:
            instructions.append("Reduce tempo — heart rate elevated")
        if self.biometrics.breathing_rate > self.target["target_breathing"] * 1.3:
            instructions.append("Add deeper ambient layers — breathing fast")
        if stress > 0.6:
            instructions.append("Increase calmness — stress level high")
            instructions.append("Reduce high frequencies")
        if self.biometrics.dominant_brainwave != self.target["target_brainwave"]:
            instructions.append(f"Strengthen {self.target['target_brainwave']} wave binaural entrainment")

        if not instructions:
            instructions.append("Maintain current state — all metrics on target")

        return instructions

    def get_session_summary(self) -> Dict[str, Any]:
        """Get summary of the adaptive session."""
        if not self.history:
            return {}

        hr_values = [h["biometrics"]["heart_rate"] for h in self.history]
        stress_values = [h["biometrics"]["stress_level"] for h in self.history]

        return {
            "total_steps": self._step,
            "goal": self.goal,
            "duration_estimate": f"{self._step * 5}s (5s per step)",
            "hr_start": hr_values[0],
            "hr_end": hr_values[-1],
            "hr_min": min(hr_values),
            "hr_trend": "decreasing" if hr_values[-1] < hr_values[0] else "increasing",
            "stress_start": stress_values[0],
            "stress_end": stress_values[-1],
            "stress_improved": stress_values[-1] < stress_values[0],
        }
