"""Data shapes passed between the ingest and retrieval steps."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Document:
    """One documentation page after loading and cleaning. Holds a stable ID taken
    from the file path, the page title, the public URL of the page, the cleaned
    markdown body, and any extra front-matter fields kep for later filtering."""

    doc_id: str
    title: str
    url: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Chunk:
    """A piece of a Document small enough to embed. Keeps a link back to its parent
    document, its position within that document, and the page URL, so any search
    result can be traced to the exact page it came from and cited in an answer."""

    chunk_id: str
    doc_id: str
    position: int
    text: str
    title: str
    url: str


@dataclass
class RetrievedChunk:
    """A Chunk returned by a search, together with its score and rank. A higher
    score means a closer match to the query. Rank starts at 1 for the best match.
    Evaluation metrics such as recall@k and MRR are computed from these results."""

    chunk: Chunk
    score: float
    rank: int
