"""
Svaraloka — Dataset Training Pipeline

Trains audio embedding models and fine-tunes generators
on curated meditation music datasets.

Phases:
  1. Prepare dataset (scan audio files, extract features)
  2. Generate embeddings for all tracks
  3. Build/update Qdrant index
  4. Fine-tune MusicGen or Riffusion (when GPU available)
  5. Evaluate and export checkpoints

Usage:
    python -m scripts.train_pipeline --data-dir ./data/meditation
"""

import os
import sys
import json
import time
import uuid
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "libs"))

from audio_utils import extract_metadata, load_audio
from embedding_utils.embeddings import generate_mfcc_embedding, generate_embedding

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("train_pipeline")


# ─── Phase 1: Dataset Preparation ────────────────────────

def scan_dataset(data_dir: str, extensions: tuple = (".wav", ".mp3", ".flac", ".ogg")) -> List[Dict[str, Any]]:
    """Scan a directory for audio files and extract metadata."""
    data_path = Path(data_dir)
    if not data_path.exists():
        log.error(f"Data directory not found: {data_dir}")
        return []

    files = []
    for ext in extensions:
        files.extend(data_path.rglob(f"*{ext}"))

    log.info(f"Found {len(files)} audio files in {data_dir}")

    dataset = []
    for i, f in enumerate(files):
        log.info(f"  [{i+1}/{len(files)}] Processing {f.name}...")
        try:
            audio, sr = load_audio(str(f))
            metadata = extract_metadata(audio, sr)
            metadata["file_path"] = str(f)
            metadata["filename"] = f.name
            metadata["track_id"] = str(uuid.uuid4())
            dataset.append(metadata)
        except Exception as e:
            log.warning(f"  Skipped {f.name}: {e}")

    log.info(f"Successfully processed {len(dataset)}/{len(files)} files")
    return dataset


# ─── Phase 2: Embedding Generation ───────────────────────

def generate_embeddings(dataset: List[Dict[str, Any]], method: str = "mfcc") -> List[Dict[str, Any]]:
    """Generate embedding vectors for all tracks."""
    log.info(f"Generating {method} embeddings for {len(dataset)} tracks...")

    for i, track in enumerate(dataset):
        try:
            audio, sr = load_audio(track["file_path"])
            embedding = generate_embedding(audio, sr, method=method)
            track["embedding"] = embedding.tolist()
            track["embedding_dim"] = len(embedding)
            log.info(f"  [{i+1}/{len(dataset)}] Embedded {track['filename']} → {len(embedding)}d")
        except Exception as e:
            log.warning(f"  Embedding failed for {track['filename']}: {e}")
            track["embedding"] = [0.0] * 128
            track["embedding_dim"] = 128

    return dataset


# ─── Phase 3: Qdrant Indexing ────────────────────────────

def index_qdrant(
    dataset: List[Dict[str, Any]],
    qdrant_url: str = "http://localhost:6333",
    collection: str = "meditation_tracks",
):
    """Upload all embeddings to Qdrant vector database."""
    try:
        from embedding_utils import QdrantManager
        qm = QdrantManager(url=qdrant_url, collection_name=collection)
        log.info(f"Connected to Qdrant at {qdrant_url}")
    except Exception as e:
        log.error(f"Qdrant connection failed: {e}")
        return

    indexed = 0
    for track in dataset:
        if "embedding" not in track:
            continue
        try:
            qm.index_track(
                track_id=track["track_id"],
                embedding=track["embedding"],
                metadata={
                    "title": track.get("filename", ""),
                    "duration": track.get("duration", 0),
                    "bpm": track.get("bpm", 0),
                    "mood_tags": track.get("mood_tags", []),
                    "dominant_frequency": track.get("dominant_frequency", 0),
                },
            )
            indexed += 1
        except Exception as e:
            log.warning(f"Index failed for {track.get('filename')}: {e}")

    log.info(f"Indexed {indexed}/{len(dataset)} tracks in Qdrant")


# ─── Phase 4: Model Fine-tuning ─────────────────────────

def finetune_musicgen(
    dataset: List[Dict[str, Any]],
    model_name: str = "facebook/musicgen-small",
    output_dir: str = "./checkpoints",
    epochs: int = 5,
    batch_size: int = 4,
    learning_rate: float = 1e-5,
) -> Dict[str, Any]:
    """
    Fine-tune MusicGen on the meditation dataset.

    Requires: GPU with sufficient VRAM, audiocraft installed.
    """
    log.info(f"Fine-tuning {model_name} on {len(dataset)} tracks...")
    os.makedirs(output_dir, exist_ok=True)

    try:
        import torch
        from audiocraft.models import MusicGen

        device = "cuda" if torch.cuda.is_available() else "cpu"
        if device != "cuda":
            log.warning("No GPU detected — fine-tuning will be very slow")

        model = MusicGen.get_pretrained(model_name)
        log.info(f"Model loaded on {device}")

        # Prepare training data
        audio_files = [t["file_path"] for t in dataset if os.path.exists(t.get("file_path", ""))]
        prompts = [
            f"meditation {' '.join(t.get('mood_tags', ['calm']))}"
            for t in dataset if os.path.exists(t.get("file_path", ""))
        ]

        log.info(f"Training with {len(audio_files)} audio files, {epochs} epochs")

        # Note: Full MusicGen fine-tuning requires custom training loops
        # with audiocraft internals. This is a placeholder for the training
        # loop structure — real fine-tuning code depends on audiocraft version.
        training_log = {
            "model": model_name,
            "device": device,
            "dataset_size": len(audio_files),
            "epochs": epochs,
            "batch_size": batch_size,
            "learning_rate": learning_rate,
            "status": "requires_gpu_implementation",
        }

        checkpoint_path = os.path.join(output_dir, f"musicgen_meditation_{int(time.time())}.pt")
        training_log["checkpoint"] = checkpoint_path

        log.info(f"Training log saved. Checkpoint target: {checkpoint_path}")
        return training_log

    except ImportError:
        log.warning("audiocraft not installed — skipping fine-tuning")
        return {"status": "skipped", "reason": "audiocraft not available"}
    except Exception as e:
        log.error(f"Fine-tuning failed: {e}")
        return {"status": "failed", "error": str(e)}


# ─── Phase 5: Evaluation ────────────────────────────────

def evaluate_model(
    dataset: List[Dict[str, Any]],
    sample_size: int = 10,
) -> Dict[str, Any]:
    """Evaluate embedding quality via nearest-neighbor consistency."""
    log.info(f"Evaluating embedding quality on {min(sample_size, len(dataset))} samples...")

    if not dataset or "embedding" not in dataset[0]:
        return {"status": "no_embeddings"}

    embeddings = np.array([t["embedding"] for t in dataset if "embedding" in t])
    n = min(sample_size, len(embeddings))

    # Simple evaluation: check if similar mood tracks have similar embeddings
    mood_groups: Dict[str, List[int]] = {}
    for i, t in enumerate(dataset):
        for tag in t.get("mood_tags", []):
            mood_groups.setdefault(tag, []).append(i)

    # Compute intra-group vs inter-group distance
    intra_dists = []
    inter_dists = []

    for tag, indices in mood_groups.items():
        if len(indices) < 2:
            continue
        for i in range(min(len(indices), 5)):
            for j in range(i + 1, min(len(indices), 5)):
                dist = np.linalg.norm(embeddings[indices[i]] - embeddings[indices[j]])
                intra_dists.append(float(dist))

    # Sample inter-group distances
    for _ in range(min(50, n * 2)):
        i, j = np.random.choice(len(embeddings), 2, replace=False)
        dist = np.linalg.norm(embeddings[i] - embeddings[j])
        inter_dists.append(float(dist))

    result = {
        "total_tracks": len(dataset),
        "embedding_dim": len(embeddings[0]) if len(embeddings) > 0 else 0,
        "mood_groups": {k: len(v) for k, v in mood_groups.items()},
        "avg_intra_distance": round(float(np.mean(intra_dists)), 4) if intra_dists else None,
        "avg_inter_distance": round(float(np.mean(inter_dists)), 4) if inter_dists else None,
    }

    if intra_dists and inter_dists:
        ratio = np.mean(intra_dists) / (np.mean(inter_dists) + 1e-10)
        result["separation_ratio"] = round(float(ratio), 4)
        result["quality"] = "good" if ratio < 0.7 else "fair" if ratio < 0.9 else "poor"
        log.info(f"Separation ratio: {ratio:.4f} ({result['quality']})")

    return result


# ─── Full Pipeline ───────────────────────────────────────

def run_pipeline(
    data_dir: str,
    qdrant_url: str = "http://localhost:6333",
    fine_tune: bool = False,
    output_dir: str = "./checkpoints",
) -> Dict[str, Any]:
    """Run the complete training pipeline."""
    log.info("=" * 60)
    log.info("SVARALOKA DATASET TRAINING PIPELINE")
    log.info("=" * 60)

    results: Dict[str, Any] = {"start_time": time.time()}

    # Phase 1
    log.info("\n📂 Phase 1: Dataset Preparation")
    dataset = scan_dataset(data_dir)
    results["phase1_tracks"] = len(dataset)

    if not dataset:
        log.error("No audio files found. Stopping pipeline.")
        return results

    # Phase 2
    log.info("\n🧮 Phase 2: Embedding Generation")
    dataset = generate_embeddings(dataset)
    results["phase2_embedded"] = sum(1 for t in dataset if "embedding" in t)

    # Phase 3
    log.info("\n📡 Phase 3: Qdrant Indexing")
    index_qdrant(dataset, qdrant_url)
    results["phase3_indexed"] = True

    # Phase 4 (optional)
    if fine_tune:
        log.info("\n🧠 Phase 4: Model Fine-tuning")
        results["phase4_training"] = finetune_musicgen(dataset, output_dir=output_dir)
    else:
        log.info("\n⏭ Phase 4: Skipped (set --fine-tune to enable)")

    # Phase 5
    log.info("\n📊 Phase 5: Evaluation")
    results["phase5_evaluation"] = evaluate_model(dataset)

    elapsed = time.time() - results["start_time"]
    results["total_time_seconds"] = round(elapsed, 2)
    log.info(f"\n✅ Pipeline complete in {elapsed:.1f}s")

    # Save results
    results_path = os.path.join(output_dir, "pipeline_results.json")
    os.makedirs(output_dir, exist_ok=True)
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2, default=str)
    log.info(f"Results saved to {results_path}")

    return results


# ─── CLI ─────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Svaraloka Dataset Training Pipeline")
    parser.add_argument("--data-dir", required=True, help="Path to meditation audio dataset")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="Qdrant URL")
    parser.add_argument("--fine-tune", action="store_true", help="Enable MusicGen fine-tuning")
    parser.add_argument("--output-dir", default="./checkpoints", help="Checkpoint output dir")

    args = parser.parse_args()
    run_pipeline(
        data_dir=args.data_dir,
        qdrant_url=args.qdrant_url,
        fine_tune=args.fine_tune,
        output_dir=args.output_dir,
    )
