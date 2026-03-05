"""
Svaraloka — Riffusion Model Wrapper

Riffusion generates music from text prompts by producing spectrograms
with a fine-tuned Stable Diffusion model and converting them to audio.

When available, uses the riffusion pipeline from HuggingFace.
Falls back to the existing FallbackGenerator when Riffusion is not installed.

Usage:
    riff = RiffusionGenerator()
    result = riff.generate("calm ambient meditation", duration=30)
"""

import os
import uuid
import numpy as np
from typing import Dict, Any, Optional

try:
    import soundfile as sf
except ImportError:
    sf = None


class RiffusionGenerator:
    """
    Generate music using Riffusion (Stable Diffusion fine-tuned on spectrograms).

    Pipeline:
      1. Text → Spectrogram image (via diffusion model)
      2. Spectrogram → Audio (via Griffin-Lim or inverse STFT)
    """

    def __init__(self, output_dir: str = "/app/output", device: str = "auto"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        self.pipeline = None
        self.device = device
        self._available = False

        try:
            import torch
            from diffusers import StableDiffusionPipeline

            model_id = "riffusion/riffusion-model-v1"
            dev = device if device != "auto" else ("cuda" if torch.cuda.is_available() else "cpu")

            self.pipeline = StableDiffusionPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if dev == "cuda" else torch.float32,
            ).to(dev)
            self.device = dev
            self._available = True
            print(f"✅ Riffusion loaded on {dev}")
        except Exception as e:
            print(f"⚠️  Riffusion not available: {e}")
            self._available = False

    @property
    def available(self) -> bool:
        return self._available

    def generate(
        self,
        prompt: str,
        duration: int = 30,
        sr: int = 44100,
        negative_prompt: str = "vocals, voice, singing, lyrics, speech",
        num_inference_steps: int = 50,
        guidance_scale: float = 7.5,
    ) -> Dict[str, Any]:
        """
        Generate audio from a text prompt using Riffusion.

        Args:
            prompt: Text description of desired music.
            duration: Target duration in seconds.
            sr: Sample rate for output.
            negative_prompt: Things to avoid in generation.
            num_inference_steps: Diffusion steps (more = higher quality).
            guidance_scale: How closely to follow the prompt.

        Returns:
            Dict with file_path, metadata, and status.
        """
        if not self._available or self.pipeline is None:
            return self._fallback_generate(prompt, duration, sr)

        try:
            # Riffusion generates a spectrogram image
            spectrogram_image = self.pipeline(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_inference_steps=num_inference_steps,
                guidance_scale=guidance_scale,
                width=512,
                height=512,
            ).images[0]

            # Convert spectrogram to audio using inverse processing
            audio = self._spectrogram_to_audio(spectrogram_image, duration, sr)

            # Save
            file_id = str(uuid.uuid4())[:8]
            filename = f"riffusion_{file_id}.wav"
            file_path = os.path.join(self.output_dir, filename)

            if sf:
                sf.write(file_path, audio.astype(np.float32), sr, subtype="PCM_16")
            else:
                from scipy.io import wavfile
                wavfile.write(file_path, sr, (audio * 32767).astype(np.int16))

            return {
                "file_path": file_path,
                "filename": filename,
                "status": "completed",
                "method": "riffusion",
                "prompt": prompt,
                "duration": duration,
                "sample_rate": sr,
                "model": "riffusion-model-v1",
            }
        except Exception as e:
            print(f"⚠️  Riffusion generation failed: {e}")
            return self._fallback_generate(prompt, duration, sr)

    def _spectrogram_to_audio(
        self,
        image,
        duration: int,
        sr: int,
    ) -> np.ndarray:
        """Convert a spectrogram image to an audio waveform."""
        # Convert PIL image to numpy
        spec = np.array(image.convert("L")).astype(np.float32) / 255.0

        # Treat image rows as frequency bins, columns as time frames
        n_fft = 2048
        hop_length = 512
        n_frames = spec.shape[1]

        # Scale spectrogram to dB range typical for audio
        spec_db = spec * 80 - 80  # Map [0,1] to [-80, 0] dB
        spec_linear = 10 ** (spec_db / 20)  # Convert dB to linear

        # Resize to proper frequency bins
        from scipy.ndimage import zoom
        target_bins = n_fft // 2 + 1
        scale_y = target_bins / spec_linear.shape[0]
        scale_x = (duration * sr / hop_length) / spec_linear.shape[1]
        spec_resized = zoom(spec_linear, (scale_y, scale_x), order=1)

        # Griffin-Lim algorithm for phase reconstruction
        audio = self._griffin_lim(spec_resized, n_fft, hop_length, n_iter=32)

        # Normalize
        peak = np.max(np.abs(audio)) + 1e-10
        audio = audio / peak * 0.85

        # Ensure correct length
        target_len = duration * sr
        if len(audio) > target_len:
            audio = audio[:target_len]
        elif len(audio) < target_len:
            audio = np.pad(audio, (0, target_len - len(audio)))

        return audio

    def _griffin_lim(
        self,
        magnitude: np.ndarray,
        n_fft: int = 2048,
        hop_length: int = 512,
        n_iter: int = 32,
    ) -> np.ndarray:
        """Griffin-Lim algorithm for phase estimation from magnitude spectrogram."""
        phase = np.exp(2j * np.pi * np.random.rand(*magnitude.shape))
        complex_spec = magnitude * phase

        for _ in range(n_iter):
            # Inverse STFT
            audio = self._istft(complex_spec, hop_length)
            # Forward STFT
            stft = self._stft(audio, n_fft, hop_length)
            # Keep original magnitude, use estimated phase
            if stft.shape == magnitude.shape:
                phase = np.exp(1j * np.angle(stft))
                complex_spec = magnitude * phase

        return self._istft(complex_spec, hop_length).real.astype(np.float64)

    def _stft(self, audio: np.ndarray, n_fft: int, hop_length: int) -> np.ndarray:
        """Simple Short-Time Fourier Transform."""
        window = np.hanning(n_fft)
        n_frames = 1 + (len(audio) - n_fft) // hop_length
        result = np.zeros((n_fft // 2 + 1, max(1, n_frames)), dtype=np.complex128)
        for i in range(n_frames):
            start = i * hop_length
            frame = audio[start:start + n_fft] * window
            result[:, i] = np.fft.rfft(frame)
        return result

    def _istft(self, stft: np.ndarray, hop_length: int) -> np.ndarray:
        """Simple Inverse STFT."""
        n_fft = (stft.shape[0] - 1) * 2
        n_frames = stft.shape[1]
        window = np.hanning(n_fft)
        audio_len = n_fft + hop_length * (n_frames - 1)
        audio = np.zeros(audio_len)
        window_sum = np.zeros(audio_len)

        for i in range(n_frames):
            frame = np.fft.irfft(stft[:, i], n=n_fft).real
            start = i * hop_length
            audio[start:start + n_fft] += frame * window
            window_sum[start:start + n_fft] += window ** 2

        # Normalize by window
        nonzero = window_sum > 1e-10
        audio[nonzero] /= window_sum[nonzero]
        return audio

    def _fallback_generate(self, prompt: str, duration: int, sr: int) -> Dict[str, Any]:
        """Fall back to synthesis when Riffusion is not available."""
        from fallback import FallbackGenerator
        fb = FallbackGenerator(output_dir=self.output_dir)
        result = fb.generate(prompt=prompt, duration=duration)
        result["method"] = "riffusion_fallback"
        result["model"] = "fallback_synthesis"
        return result
