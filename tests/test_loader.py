"""Tests for the Kubernetes docs loader."""

from pathlib import Path

import pytest

from ask_kate.loader import (
    BASE_URL,
    clean_hugo_markup,
    find_markdown_files,
    load_document,
    load_documents,
    path_to_url,
    split_front_matter,
)


def write_page(root: Path, relative: str, content: str) -> Path:
    """Create a markdown file at the given path inside a test folder, making any
    missing subfolders first. Returns the full path of the new file so tests can
    pass it straight to the loader functions."""
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


# --- find_markdown_files ---------------------------------------------------


def test_find_markdown_files_returns_sorted_md_only(tmp_path: Path) -> None:
    """Only .md files are returned, including nested ones, in sorted order."""
    write_page(tmp_path, "b.md", "x")
    write_page(tmp_path, "a/c.md", "x")
    write_page(tmp_path, "notes.txt", "x")
    result = find_markdown_files(tmp_path)
    assert len(result) == 2
    assert result == sorted(result)
    for path in result:
        assert path.suffix == ".md"


def test_find_markdown_files_raises_for_missing_folder(tmp_path: Path) -> None:
    """A folder that does not exist raises an error instead of returning []."""
    missing = tmp_path / "missing"
    with pytest.raises(ValueError):
        find_markdown_files(missing)


# --- split_front_matter ----------------------------------------------------


def test_split_front_matter_parses_yaml_and_body() -> None:
    """The YAML block becomes a dict and the body comes back without it."""
    raw = "---\ntitle: Pods\nweight: 10\n---\nHello"
    result = split_front_matter(raw)
    assert result == ({"title": "Pods", "weight": 10}, "Hello")


def test_split_front_matter_without_block_returns_empty_dict() -> None:
    """Text without front matter comes back unchanged with an empty dict."""
    raw = "Just text"
    result = split_front_matter(raw)
    assert result == ({}, "Just text")


def test_split_front_matter_unclosed_block_returns_raw() -> None:
    """An opening --- with no closing --- is treated as no front matter."""
    raw = "---\ntitle: Pods\nno closing fence"
    result = split_front_matter(raw)
    assert result == ({}, raw)


# --- clean_hugo_markup -----------------------------------------------------


def test_clean_hugo_markup_keeps_tooltip_text() -> None:
    """Glossary tooltips are replaced by their visible word, in either attribute order."""
    raw1 = 'A {{< glossary_tooltip text="Pod" term_id="pod" >}} runs.'
    raw2 = 'A {{< glossary_tooltip term_id="pod" text="Pods" >}} run.'
    assert clean_hugo_markup(raw1) == "A Pod runs."
    assert clean_hugo_markup(raw2) == "A Pods run."


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("{{< note >}}Back up first.{{< /note >}}", "Back up first."),
        ('{{% code_sample file="pods/simple-pod.yaml" %}}', ""),
        ("<!-- overview -->\nIntro text", "Intro text"),
        ("text\n\n\n\n\nmore", "text\n\nmore"),
    ],
)
def test_clean_hugo_markup_removes_markup(raw: str, expected: str) -> None:
    """Hugo tags and HTML comments are removed and extra blank lines collapse."""
    assert clean_hugo_markup(raw) == expected


def test_clean_hugo_markup_keeps_go_templates() -> None:
    """kubectl Go templates are real content and must survive cleaning."""
    raw = "kubectl get pods -o go-template='{{range .items}}{{.metadata.name}}{{end}}'"
    assert clean_hugo_markup(raw) == raw


# --- path_to_url -----------------------------------------------------------


@pytest.mark.parametrize(
    ("relative", "expected"),
    [
        ("_index.md", BASE_URL),
        ("concepts/workloads/pods/_index.md", BASE_URL + "concepts/workloads/pods/"),
        (
            "tasks/run-application/scale-deployment.md",
            BASE_URL + "tasks/run-application/scale-deployment/",
        ),
    ],
)
def test_path_to_url(tmp_path: Path, relative: str, expected: str) -> None:
    """Index pages map to their folder, normal pages drop .md, and every URL ends in /."""
    path = tmp_path / relative
    result = path_to_url(path, tmp_path)
    assert result == expected


# --- load_document / load_documents ----------------------------------------


def test_load_document_builds_document(tmp_path: Path) -> None:
    """A normal page becomes a Document with the right id, title, URL and clean text."""
    path = write_page(
        tmp_path,
        "concepts/pods/_index.md",
        '---\ntitle: Pods\n---\nA {{< glossary_tooltip text="Pod" term_id="pod" >}} runs.',
    )
    doc = load_document(path, tmp_path)
    assert doc is not None
    assert doc.doc_id == "concepts/pods/_index.md"
    assert doc.title == "Pods"
    assert doc.url == BASE_URL + "concepts/pods/"
    assert doc.text == "A Pod runs."
    assert doc.metadata["title"] == "Pods"


def test_load_document_returns_none_for_empty_page(tmp_path: Path) -> None:
    """A page that is empty after cleaning is skipped by returning None."""
    path = write_page(tmp_path, "empty.md", "---\ntitle: Empty\n---\n<!-- body -->\n")
    doc = load_document(path, tmp_path)
    assert doc is None


def test_load_document_title_falls_back_to_file_name(tmp_path: Path) -> None:
    """Without a title in the front matter, the file name (no .md) is used."""
    path = write_page(tmp_path, "tasks/scale.md", "No front matter here.")
    doc = load_document(path, tmp_path)
    assert doc is not None
    assert doc.title == "scale"


def test_load_documents_skips_empty_pages(tmp_path: Path) -> None:
    """Loading a folder returns only the non-empty pages."""
    write_page(tmp_path, "normal.md", "---\ntitle: Normal\n---\nContent here.")
    write_page(tmp_path, "empty.md", "---\ntitle: Empty\n---\n<!-- body -->\n")
    results = load_documents(tmp_path)
    assert len(results) == 1
    assert results[0].title == "Normal"
