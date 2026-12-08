"""Embed parsed inclusion criteria on CPU using sentence-transformers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from rich.console import Console
from sentence_transformers import SentenceTransformer

from trialmap.config import Config


def run_embed(
    cfg: Config,
    batch_size: int = 64,
    force: bool = False,
) -> dict[str, Any]:
    """Embed inclusion_text for trials with criteria_parsed=True."""
    out_npy = cfg.paths.processed / "embeddings.npy"
    out_ids = cfg.paths.processed / "embedding_ids.json"

    if not force and out_npy.exists() and out_ids.exists():
        ids = json.loads(out_ids.read_text(encoding="utf-8"))
        return {"count": len(ids), "skipped": True}

    trials_path = cfg.paths.processed / "trials.jsonl"
    ids: list[str] = []
    texts: list[str] = []

    with open(trials_path, "r", encoding="utf-8") as f:
        for line in f:
            t = json.loads(line)
            if t.get("criteria_parsed") and t.get("inclusion_text"):
                ids.append(t["nct_id"])
                texts.append(t["inclusion_text"])

    console = Console()
    console.print(f"Loading {cfg.embedding_model} on CPU for {len(texts)} trials...")
    model = SentenceTransformer(cfg.embedding_model, device="cpu")
    model.max_seq_length = cfg.embedding_max_tokens

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype(np.float32)

    assert embeddings.ndim == 2 and embeddings.shape[1] == cfg.embedding_dim, (
        f"Expected dim {cfg.embedding_dim}, got {embeddings.shape}"
    )

    out_npy.parent.mkdir(parents=True, exist_ok=True)
    np.save(out_npy, embeddings)
    out_ids.write_text(json.dumps(ids), encoding="utf-8")
    console.print(f"Saved {embeddings.shape[0]} embeddings ({embeddings.shape[1]}-dim).")
    return {"count": len(ids), "dim": int(embeddings.shape[1]), "skipped": False}


def embed_phrase(phrase: str, cfg: Config) -> list[float]:
    """Embed a single query phrase on CPU and return a normalized float list."""
    model = SentenceTransformer(cfg.embedding_model, device="cpu", local_files_only=True)
    model.max_seq_length = cfg.embedding_max_tokens
    vec = model.encode(
        [phrase],
        normalize_embeddings=True,
        convert_to_numpy=True,
    )[0].astype(np.float32)
    return vec.tolist()
