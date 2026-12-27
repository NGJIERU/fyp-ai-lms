# backend/app/services/processing

Prepares materials for search and ranking.

- `__init__.py`: Exports the embedding service and quality scorer.
- `embedding_service.py`: Turns text into embeddings, locally or through OpenAI, and compares them.
- `embedding_cache.py`: Caches embeddings to avoid repeated work.
- `quality_scorer.py`: Scores materials on authority, popularity, recency and content quality.
- `deduplication.py`: Finds and merges duplicate materials.
