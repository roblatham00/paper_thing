"""
Pipeline logic for embedding abstracts.

This module contains no hard-coded paths and no CLI logic.
It operates on already-open stores.
"""

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, AutoModel


# ---------------------------------------------------------------------
# Configuration defaults (overridable by caller)
# ---------------------------------------------------------------------

DEFAULT_MAX_TOKENS = 512
DEFAULT_BATCH_SIZE = 8


# ---------------------------------------------------------------------
# Model helpers
# ---------------------------------------------------------------------

def load_specter2(model_name: str, device: str):
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name)
    model.to(device)
    model.eval()
    return tokenizer, model


def l2_normalize(v: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(v)
    return v if norm == 0 else v / norm


def embed_batch(texts, tokenizer, model, max_tokens: int, device: str):
    encoded = tokenizer(
        texts,
        padding=True,
        truncation=True,
        max_length=max_tokens,
        return_tensors="pt",
    )

    encoded = {k: v.to(device) for k, v in encoded.items()}

    with torch.no_grad():
        outputs = model(**encoded)

        # Mean pooling
        last_hidden = outputs.last_hidden_state
        last_hidden = F.normalize(last_hidden, p=2, dim=1)
        attention_mask = encoded["attention_mask"].unsqueeze(-1)

        masked = last_hidden * attention_mask
        summed = masked.sum(dim=1)
        counts = attention_mask.sum(dim=1)

        embeddings = summed / counts

    np_embeddings = embeddings.cpu().numpy()
    np_embeddings = np.stack([l2_normalize(v) for v in np_embeddings])
    return np_embeddings


# ---------------------------------------------------------------------
# Main embedding logic
# ---------------------------------------------------------------------

def embed_abstracts(
    corpus_store,
    embedding_store,
    *,
    model_name: str,
    device: str,
    batch_size: int = DEFAULT_BATCH_SIZE,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    selected_only: bool = True,
    verbose: bool = True,
):
    """
    Embed abstracts from corpus_store and store vectors in embedding_store.

    Parameters
    ----------
    corpus_store
        SQLiteStore (corpus.db)
    embedding_store
        EmbeddingStore (embeddings.db)
    model_name
        HuggingFace model identifier
    device
        'cpu' or 'cuda'
    selected_only
        If True, embed only selected abstracts
    """

    tokenizer, model = load_specter2(model_name, device)

    abstracts = corpus_store.fetch_abstracts(
        selected_only=selected_only
    )

    if verbose:
        print(f"Found {len(abstracts)} abstracts")

    batch_texts = []
    batch_ids = []

    embedded = 0
    skipped = 0

    for abstract in abstracts:
        if embedding_store.has_embedding(abstract["abstract_id"], model_name):
            skipped += 1
            continue

        # SPECTER-style input: title + abstract
        title = abstract["title"]
        if title:
            text = f"{title}. {abstract['abstract_text']}"
        else:
            text = abstract["abstract_text"]

        batch_texts.append(text)
        batch_ids.append(abstract["abstract_id"])

        if len(batch_texts) >= batch_size:
            vectors = embed_batch(
                batch_texts,
                tokenizer,
                model,
                max_tokens,
                device,
            )

            for aid, vec in zip(batch_ids, vectors):
                embedding_store.insert_embedding(
                    abstract_id=aid,
                    model=model_name,
                    vector=vec.astype(np.float32).tobytes(),
                    dimensions=vec.shape[0],
                )
                embedded += 1

            batch_texts.clear()
            batch_ids.clear()

    # Flush remainder
    if batch_texts:
        vectors = embed_batch(
            batch_texts,
            tokenizer,
            model,
            max_tokens,
            device,
        )
        for aid, vec in zip(batch_ids, vectors):
            embedding_store.insert_embedding(
                abstract_id=aid,
                model=model_name,
                vector=vec.astype(np.float32).tobytes(),
                dimensions=vec.shape[0],
            )
            embedded += 1

    if verbose:
        print(f"Embedded: {embedded}")
        print(f"Skipped:  {skipped}")

    return {
        "embedded": embedded,
        "skipped": skipped,
        "model": model_name,
    }

