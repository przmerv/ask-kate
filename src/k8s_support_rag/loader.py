"""Load Kubernetes documentation pages from disk into Document objects."""

import logging
import re
from pathlib import Path
from typing import Any

import yaml

from k8s_support_rag.models import Document

BASE_URL = "https://kubernetes.io/docs/"
GLOSSARY_TOOLTIP = re.compile(r'\{\{<\s*glossary_tooltip\b[^>]*?\btext="([^"]*)"[^>]*?>\}\}')
ANGLE_TAG = re.compile(r"\{\{<.*?>\}\}", re.DOTALL)
PERCENT_TAG = re.compile(r"\{\{%.*?%\}\}", re.DOTALL)
EXTRA_BLANK_LINES = re.compile(r"\n{3,}")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)

logger = logging.getLogger(__name__)


def find_markdown_files(docs_root: Path) -> list[Path]:
    """Walk the documentation folder and collect every markdown file inside it,
    including files in nested subfolders. Returns the paths sorted alphabetically
    so that repeated runs always process the files in the same order."""
    if not docs_root.is_dir():
        raise ValueError(f"docs_root must be a directory, got {docs_root}")

    md_list = sorted(docs_root.rglob("*.md"))
    return md_list


def split_front_matter(raw: str) -> tuple[dict[str, Any], str]:
    """Separate the YAML block at the top of a Hugo markdown file from the page
    body. Returns the parsed block as a dictionary and the remaining body.
    Files without a block return an empty dictionary and the full text."""

    if not raw.startswith("---"):
        return {}, raw

    parts = raw.split("---", maxsplit=2)
    if len(parts) < 3:
        return {}, raw

    yaml_text = parts[1]
    body = parts[2]

    metadata = yaml.safe_load(yaml_text)
    if metadata is None:
        metadata = {}

    return metadata, body.lstrip("\n")


def clean_hugo_markup(body: str) -> str:
    """Remove Hugo template tags from a page body. These tags look like {{< ... >}}
    or {{% ... %}} and control how the website renders, not what the page says.
    Leaves normal markdown, code blocks and headings in place, and collapses any
    run of three or more blank lines into one blank line."""
    body = GLOSSARY_TOOLTIP.sub(r"\1", body)
    body = ANGLE_TAG.sub("", body)
    body = PERCENT_TAG.sub("", body)
    body = EXTRA_BLANK_LINES.sub("\n\n", body)
    body = HTML_COMMENT.sub("", body)
    return body.strip()


def path_to_url(path: Path, docs_root: Path) -> str:
    """Convert a markdown file path into the public kubernetes.io address of that
    page. The path is taken relative to the docs folder, the .md extension is
    dropped, and an _index.md file maps to its folder's address. Every address
    ends with a forward slash."""
    relative = path.relative_to(docs_root)
    without_ext = relative.with_suffix("")

    if without_ext.name == "_index":
        without_ext = without_ext.parent

    slug = without_ext.as_posix()

    if slug == ".":
        return BASE_URL

    return BASE_URL + slug + "/"


def load_document(path: Path, docs_root: Path) -> Document | None:
    """Read one markdown file and turn it into a Document by splitting off the
    front matter, cleaning Hugo tags from the body and building the page URL.
    Returns None for pages with an empty body after cleaning, since they hold
    nothing worth searching."""
    raw = path.read_text(encoding="utf-8")
    metadata, body = split_front_matter(raw)
    text = clean_hugo_markup(body)

    if not text:
        return None

    doc_id = path.relative_to(docs_root).as_posix()
    title = metadata.get("title", path.stem)
    url = path_to_url(path, docs_root)

    return Document(doc_id=doc_id, title=str(title), url=url, text=text, metadata=metadata)


def load_documents(docs_root: Path) -> list[Document]:
    """Load every page in the documentation folder into a list of Documents,
    skipping pages that come back empty. This is the single entry point the
    ingest pipeline calls. The number of skipped pages is logged so the corpus
    size can be checked against the pinned file count."""
    paths = find_markdown_files(docs_root)
    documents: list[Document] = []
    skipped = 0

    for path in paths:
        doc = load_document(path, docs_root)
        if doc is None:
            skipped += 1
            continue
        documents.append(doc)

    logger.info(
        "Loaded %d documents, skipped %d empty pages (of %d files)",
        len(documents),
        skipped,
        len(paths),
    )
    return documents
