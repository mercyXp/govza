"""Embedding generation (OpenAI with safe deterministic fallback) and similarity math."""

from __future__ import annotations

import logging
import math
from typing import List, Optional
import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def generate_embedding(text: str) -> tuple[Optional[List[float]], str]:
    """
    Generate an embedding vector via the configured AI provider when credentials exist.
    Returns (vector_or_none, model_label).
    """
    settings = get_settings()
    if not settings.ai_configured or not settings.openai_api_key:
        return None, "lexical-fallback-v1"

    try:
        from openai import AsyncOpenAI

        client_kwargs = {"api_key": settings.openai_api_key}
        if settings.ai_base_url:
            client_kwargs["base_url"] = settings.ai_base_url
        client = AsyncOpenAI(**client_kwargs)
        resp = await client.embeddings.create(
            model=settings.ai_embedding_model,
            input=text[:8000],
        )
        return list(resp.data[0].embedding), settings.ai_embedding_model
    except Exception as exc:
        logger.warning("Embedding API call failed; falling back to lexical scoring: %s", exc)
        return None, "lexical-fallback-v1"


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two equal-length float vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0 or math.isnan(denom):
        return 0.0
    return float(np.dot(a, b) / denom)
