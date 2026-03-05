"""
Frequency reference tables and utilities for meditation music.
Includes chakra frequencies, solfeggio scale, and healing tones.
"""

from typing import Dict, Any, List, Optional


# Chakra frequency map (Hz)
CHAKRA_FREQUENCIES = {
    "root": {
        "name": "Muladhara (Root)",
        "frequency": 256,
        "note": "C",
        "color": "Red",
        "element": "Earth",
        "mantra": "LAM",
        "purpose": "Grounding, stability, security",
    },
    "sacral": {
        "name": "Svadhisthana (Sacral)",
        "frequency": 288,
        "note": "D",
        "color": "Orange",
        "element": "Water",
        "mantra": "VAM",
        "purpose": "Creativity, emotions, sexuality",
    },
    "solar_plexus": {
        "name": "Manipura (Solar Plexus)",
        "frequency": 320,
        "note": "E",
        "color": "Yellow",
        "element": "Fire",
        "mantra": "RAM",
        "purpose": "Willpower, confidence, self-esteem",
    },
    "heart": {
        "name": "Anahata (Heart)",
        "frequency": 341.3,
        "note": "F",
        "color": "Green",
        "element": "Air",
        "mantra": "YAM",
        "purpose": "Love, compassion, healing",
    },
    "throat": {
        "name": "Vishuddha (Throat)",
        "frequency": 384,
        "note": "G",
        "color": "Blue",
        "element": "Ether",
        "mantra": "HAM",
        "purpose": "Communication, expression, truth",
    },
    "third_eye": {
        "name": "Ajna (Third Eye)",
        "frequency": 426.7,
        "note": "A",
        "color": "Indigo",
        "element": "Light",
        "mantra": "OM",
        "purpose": "Intuition, insight, imagination",
    },
    "crown": {
        "name": "Sahasrara (Crown)",
        "frequency": 480,
        "note": "B",
        "color": "Violet",
        "element": "Thought",
        "mantra": "Silence/AUM",
        "purpose": "Spiritual connection, enlightenment",
    },
}


# Solfeggio frequencies (Hz)
SOLFEGGIO_FREQUENCIES = {
    174: {
        "name": "Foundation",
        "purpose": "Pain relief, natural anesthetic",
        "note": "Ut",
    },
    285: {
        "name": "Quantum Cognition",
        "purpose": "Tissue healing, cellular regeneration",
        "note": "Re",
    },
    396: {
        "name": "Liberation",
        "purpose": "Liberating guilt and fear",
        "note": "Ut",
    },
    417: {
        "name": "Transformation",
        "purpose": "Undoing situations, facilitating change",
        "note": "Re",
    },
    528: {
        "name": "Miracle / Love",
        "purpose": "DNA repair, transformation, miracles",
        "note": "Mi",
    },
    639: {
        "name": "Connection",
        "purpose": "Harmonizing relationships",
        "note": "Fa",
    },
    741: {
        "name": "Awakening Intuition",
        "purpose": "Awakening intuition, problem solving",
        "note": "Sol",
    },
    852: {
        "name": "Returning to Spiritual Order",
        "purpose": "Spiritual awakening, higher order",
        "note": "La",
    },
    963: {
        "name": "Divine Consciousness",
        "purpose": "Connection to higher self, oneness",
        "note": "Si",
    },
}


# Special frequencies
SPECIAL_FREQUENCIES = {
    "schumann": {
        "frequency": 7.83,
        "name": "Schumann Resonance",
        "purpose": "Earth's natural frequency, grounding",
    },
    "om": {
        "frequency": 136.1,
        "name": "Om / Cosmic Pitch",
        "purpose": "Universal resonance, meditation",
    },
    "earth_year": {
        "frequency": 136.1,
        "name": "Earth Year Tone",
        "purpose": "Harmony with Earth's orbit",
    },
    "golden_ratio": {
        "frequency": 432,
        "name": "Verdi Tuning",
        "purpose": "Natural harmonic tuning, relaxation",
    },
}


def get_frequency_info(frequency: float, tolerance: float = 5.0) -> Optional[Dict[str, Any]]:
    """
    Look up information about a frequency.

    Args:
        frequency: Frequency in Hz.
        tolerance: Match tolerance in Hz.

    Returns:
        Frequency info dict or None.
    """
    # Check chakra frequencies
    for key, info in CHAKRA_FREQUENCIES.items():
        if abs(info["frequency"] - frequency) <= tolerance:
            return {"type": "chakra", "key": key, **info}

    # Check solfeggio frequencies
    for freq, info in SOLFEGGIO_FREQUENCIES.items():
        if abs(freq - frequency) <= tolerance:
            return {"type": "solfeggio", "frequency": freq, **info}

    # Check special frequencies
    for key, info in SPECIAL_FREQUENCIES.items():
        if abs(info["frequency"] - frequency) <= tolerance:
            return {"type": "special", "key": key, **info}

    return None


def get_all_frequencies() -> Dict[str, List[Dict[str, Any]]]:
    """Get all frequency references organized by type."""
    return {
        "chakra": [
            {"key": k, **v} for k, v in CHAKRA_FREQUENCIES.items()
        ],
        "solfeggio": [
            {"frequency": k, **v} for k, v in SOLFEGGIO_FREQUENCIES.items()
        ],
        "special": [
            {"key": k, **v} for k, v in SPECIAL_FREQUENCIES.items()
        ],
    }


def suggest_frequencies(intent: str) -> List[Dict[str, Any]]:
    """
    Suggest frequencies based on user intent.

    Args:
        intent: Natural language intent (e.g., "healing", "focus", "sleep").

    Returns:
        List of suggested frequencies with explanations.
    """
    intent_lower = intent.lower()
    suggestions = []

    intent_map = {
        "healing": [528, "heart"],
        "sleep": ["delta", 174],
        "meditation": ["om", "theta", "third_eye"],
        "focus": ["alpha", "beta"],
        "relaxation": ["alpha", "schumann"],
        "creativity": ["theta", "sacral"],
        "grounding": ["schumann", "root"],
        "love": [528, "heart", 639],
        "intuition": [741, "third_eye"],
        "spiritual": [963, "crown", 852],
        "anxiety": ["alpha", "heart", 528],
        "pain": [174, 285, "delta"],
        "energy": ["solar_plexus", "beta"],
    }

    for keyword, freq_keys in intent_map.items():
        if keyword in intent_lower:
            for key in freq_keys:
                if isinstance(key, int):
                    if key in SOLFEGGIO_FREQUENCIES:
                        suggestions.append({
                            "type": "solfeggio",
                            "frequency": key,
                            **SOLFEGGIO_FREQUENCIES[key],
                        })
                elif isinstance(key, str):
                    if key in CHAKRA_FREQUENCIES:
                        suggestions.append({
                            "type": "chakra",
                            "key": key,
                            **CHAKRA_FREQUENCIES[key],
                        })
                    elif key in SPECIAL_FREQUENCIES:
                        suggestions.append({
                            "type": "special",
                            "key": key,
                            **SPECIAL_FREQUENCIES[key],
                        })
                    elif key in ("delta", "theta", "alpha", "beta", "gamma"):
                        from .binaural import BRAINWAVE_TABLE
                        if key in BRAINWAVE_TABLE:
                            suggestions.append({
                                "type": "brainwave",
                                "key": key,
                                "frequency": BRAINWAVE_TABLE[key]["default"],
                                **BRAINWAVE_TABLE[key],
                            })

    return suggestions
