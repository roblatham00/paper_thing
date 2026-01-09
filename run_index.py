from paper_corpus.pipeline.build_faiss import build_faiss_index

build_faiss_index(
    embeddings_db="embeddings.db",
    model_name="allenai/specter2_base",
    index_path="faiss/abstracts_specter2.faiss",
    dim=768,
    overwrite=True,
)
