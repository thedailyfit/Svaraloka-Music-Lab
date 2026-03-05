"""
MusicGen wrapper for AI music generation.
Falls back to FallbackGenerator when MusicGen/GPU unavailable.
"""

import os
import uuid
import numpy as np
from typing import Optional, Dict, Any

try:
    from audiocraft.models import MusicGen as MusicGenModel
    import torch
    MUSICGEN_AVAILABLE = True
except ImportError:
    MUSICGEN_AVAILABLE = False

from .fallback import FallbackGenerator


# Style → prompt prefix map (enriches user prompts for MusicGen)
STYLE_PROMPTS = {
    "ambient": "ambient, atmospheric, dreamy, slow evolving pads,",
    "meditation": "meditation music, peaceful, calm, serene, gentle,",
    "healing": "healing frequency, soothing, restorative, harmonic,",
    "chakra": "chakra meditation, resonant tones, sacred, harmonic bowls,",
    "nature": "nature sounds, organic, flowing water, birdsong, wind,",
    "binaural": "binaural beat, stereo tones, pulsating, brainwave,",
    "drone": "drone music, sustained low tones, deep, hypnotic,",
    "motivational": "motivational instrumental, uplifting, inspiring, cinematic,",
    "sleep": "sleep music, gentle lullaby, soft, barely audible, very slow,",
    "focus": "focus music, concentration, lo-fi ambient, steady rhythm,",
}


class MusicGenerator:
    """
    AI Music Generator.
    Uses Meta MusicGen when available, falls back to DSP synthesis.
    """

    def __init__(
        self,
        model_name: str = "facebook/musicgen-small",
        output_dir: str = "./output",
        use_gpu: bool = True,
    ):
        self.output_dir = output_dir
        self.model = None
        self.fallback = FallbackGenerator(output_dir=output_dir)
        self._generation_count = 0
        os.makedirs(output_dir, exist_ok=True)

        if MUSICGEN_AVAILABLE:
            try:
                device = "cuda" if use_gpu and torch.cuda.is_available() else "cpu"
                self.model = MusicGenModel.get_pretrained(model_name)
                self.model.set_generation_params(duration=30)
                print(f"✅ MusicGen loaded on {device}")
            except Exception as e:
                print(f"⚠️  MusicGen unavailable: {e}. Using fallback generator.")
                self.model = None
        else:
            print("ℹ️  audiocraft not installed. Using fallback generator.")

    def generate(
        self,
        prompt: str,
        duration: int = 30,
        sr: int = 32000,
        frequency: Optional[float] = None,
        style: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate music from a text prompt.

        Args:
            prompt: Text description of desired music.
            duration: Duration in seconds.
            sr: Sample rate.
            frequency: Optional base frequency in Hz (incorporated into generation).
            style: Optional style preset (ambient, meditation, healing, etc.).

        Returns:
            Dictionary with file_path, duration, prompt, method, etc.
        """
        # Build enriched prompt
        enriched = self._build_prompt(prompt, frequency, style)

        if self.model is not None:
            result = self._generate_musicgen(enriched, duration, sr, frequency)
        else:
            result = self.fallback.generate(
                prompt=enriched,
                duration=duration,
                sr=sr,
                base_frequency=frequency,
                style=style,
            )

        self._generation_count += 1
        result["original_prompt"] = prompt
        result["enriched_prompt"] = enriched
        result["frequency"] = frequency
        result["style"] = style
        result["generation_id"] = self._generation_count
        return result

    def _build_prompt(
        self,
        prompt: str,
        frequency: Optional[float],
        style: Optional[str],
    ) -> str:
        """Build an enriched prompt for MusicGen."""
        parts = []

        # Add style prefix
        if style and style.lower() in STYLE_PROMPTS:
            parts.append(STYLE_PROMPTS[style.lower()])

        # Add frequency hint
        if frequency:
            if frequency < 20:
                parts.append("infrasonic, deep vibration,")
            elif frequency < 100:
                parts.append(f"deep bass tone at {frequency:.0f}Hz,")
            elif frequency < 500:
                parts.append(f"warm mid-range tone, {frequency:.0f}Hz fundamental,")
            else:
                parts.append(f"bright harmonic tone at {frequency:.0f}Hz,")

        parts.append(prompt)

        # Always ensure instrumental
        parts.append("instrumental only, no vocals, no lyrics")

        return " ".join(parts)

    def _generate_musicgen(
        self,
        prompt: str,
        duration: int,
        sr: int,
        frequency: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Generate using MusicGen model."""
        try:
            self.model.set_generation_params(duration=duration)
            wav = self.model.generate([prompt])

            # Save output
            file_id = str(uuid.uuid4())[:8]
            filename = f"musicgen_{file_id}.wav"
            file_path = os.path.join(self.output_dir, filename)

            audio_data = wav[0].cpu().numpy()

            # If stereo (channels, samples), average to mono for processing
            if audio_data.ndim > 1:
                audio_mono = audio_data.mean(axis=0)
            else:
                audio_mono = audio_data

            from scipy.io import wavfile

            # Normalize and convert
            peak = np.max(np.abs(audio_mono)) + 1e-10
            audio_norm = audio_mono / peak * 0.85
            audio_int = (audio_norm * 32767).astype(np.int16)
            wavfile.write(file_path, sr, audio_int)

            return {
                "file_path": file_path,
                "filename": filename,
                "duration": duration,
                "sample_rate": sr,
                "prompt": prompt,
                "method": "musicgen",
                "category": "meditation",
            }
        except Exception as e:
            print(f"MusicGen generation failed: {e}. Falling back.")
            return self.fallback.generate(
                prompt=prompt,
                duration=duration,
                sr=sr,
                base_frequency=frequency,
            )

    @property
    def is_ai_available(self) -> bool:
        """Check if AI model is loaded."""
        return self.model is not None

    @property
    def generation_count(self) -> int:
        return self._generation_count
