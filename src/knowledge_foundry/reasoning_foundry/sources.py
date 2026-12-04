"""Resolve original-byte PDF/HTML evidence with the rf-2 locator convention."""
import hashlib
from pathlib import Path

from lxml import html

from knowledge_foundry.shared.paths import run_path
from .contracts import record_key, validate_record


def _page_text(content, number):
    import pypdfium2 as pdfium

    with pdfium.PdfDocument(content) as pdf:
        if number > len(pdf):
            raise ValueError("PDF page does not exist")
        return pdf[int(number) - 1].get_textpage().get_text_bounded(errors="strict")


def original_bytes(root, source):
    validate_record(source, "source")
    root = Path(root).resolve(strict=True)
    original = run_path(root, source["path"]).resolve(strict=True)
    if not original.is_relative_to(root):
        raise ValueError("original outside source root")
    if not original.is_file():
        raise ValueError("original must be a regular file")
    content = original.read_bytes()
    if hashlib.sha256(content).hexdigest() != source["sha256"]:
        raise ValueError("original digest differs")
    return content


def resolve_passage(root, source, passage):
    """Reopen the pinned original and check the exact half-open character span."""
    validate_record(source, "source")
    validate_record(passage, "passage")
    if passage["source"] != record_key(source):
        raise ValueError("passage refers to a different source version")
    content = original_bytes(root, source)
    locator = passage["locator"]
    if source["media_type"] == "application/pdf" and "page" in locator:
        text = _page_text(content, locator["page"])
    elif source["media_type"] == "text/html" and "element_id" in locator:
        document = html.document_fromstring(content, parser=html.HTMLParser(no_network=True))
        elements = document.xpath("//*[@id=$id]", id=locator["element_id"])
        if len(elements) != 1:
            raise ValueError("HTML locator must select exactly one element")
        text = elements[0].text_content()
    else:
        raise ValueError("locator does not match source media type")

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    start, end = int(locator["start"]), int(locator["end"])
    if end > len(text) or text[start:end] != passage["excerpt"]:
        raise ValueError("located text differs from the exact excerpt")
    return text[start:end]
