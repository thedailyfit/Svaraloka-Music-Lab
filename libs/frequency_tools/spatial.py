"""
Svaraloka Music Lab — Spatial Audio Engine

Applies 3D spatial panning and room emulation to stereo or mono signals
to create an immersive "spatial audio meditation" experience.
Uses LFO-driven auto-panning and Haas effect delays for perceived width.
"""

import numpy as np

class SpatialAudioProcessor:
    def __init__(self, sr: int = 44100):
        self.sr = sr

    def apply_spatial_movement(
        self, 
        signal: np.ndarray, 
        pan_rate: float = 0.05, 
        width: float = 1.0,
        room_size: float = 0.6
    ) -> np.ndarray:
        """
        Apply slow 3D LFO panning and Haas width enhancement.
        signal: 1D mono or 2D stereo numpy array (samples x channels).
        pan_rate: speed of circular movement (Hz).
        width: stereo width multiplier.
        """
        if len(signal.shape) == 1:
            # Convert mono to stereo
            signal = np.column_stack([signal, signal])
            
        n_samples = signal.shape[0]
        t = np.linspace(0, n_samples / self.sr, n_samples, endpoint=False)
        
        # 1. Slow Auto-Panning (LFO)
        # Pan varies from -1 (left) to 1 (right)
        lfo = np.sin(2 * np.pi * pan_rate * t) * (width * 0.5)
        
        # Power panning law
        pan_left = np.cos(np.pi / 4 * (lfo + 1))
        pan_right = np.sin(np.pi / 4 * (lfo + 1))
        
        spatial = np.zeros_like(signal)
        spatial[:, 0] = signal[:, 0] * pan_left
        spatial[:, 1] = signal[:, 1] * pan_right
        
        # 2. Haas Effect (Delay left/right slightly for 3D width)
        delay_ms = 15.0 * width
        delay_samples = int((delay_ms / 1000.0) * self.sr)
        
        if delay_samples > 0:
            delayed = np.zeros_like(spatial)
            delayed[delay_samples:, 1] = spatial[:-delay_samples, 1]
            spatial[:, 1] = (spatial[:, 1] + delayed[:, 1]) * 0.5
            
        # 3. Simple Room Reflexion (Convolution reverb mock)
        reflex_delay = int(0.04 * self.sr)
        if room_size > 0:
            room = np.zeros_like(spatial)
            room[reflex_delay:] = spatial[:-reflex_delay] * room_size
            spatial += room
            
        # Normalize
        peak = np.max(np.abs(spatial)) + 1e-10
        return spatial / peak * 0.9

def process_file_spatial(input_path: str, output_path: str, pan_rate: float = 0.02, width: float = 0.8):
    """Utility to process a WAV file with spatial audio."""
    try:
        import soundfile as sf
        audio, sr = sf.read(input_path)
        processor = SpatialAudioProcessor(sr=sr)
        spatial = processor.apply_spatial_movement(audio, pan_rate=pan_rate, width=width)
        sf.write(output_path, spatial, sr, subtype='PCM_16')
        return True
    except Exception as e:
        print(f"Error applying spatial audio: {e}")
        return False
