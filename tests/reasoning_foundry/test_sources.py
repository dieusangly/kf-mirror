import hashlib
import json

from jsonschema import ValidationError
import pytest

from knowledge_foundry.reasoning_foundry.sources import resolve_passage
from knowledge_foundry.shared.paths import REPOSITORY_ROOT


FIXTURE = REPOSITORY_ROOT / "examples/reasoning-foundry"


@pytest.fixture(params=["html", "pdf"])
def records(request):
    source, passage, _ = json.loads((FIXTURE / "records.json").read_bytes())
    if request.param == "pdf":
        source.update(media_type="application/pdf", path="parcel-policy.pdf",
                      sha256="fec871849cbaf90d20c36b4494ce4886a1b00a4409a9ebd60e3d83e2c04b0af0")
        passage["locator"].pop("element_id")
        passage["locator"]["page"] = 1
    return source, passage


def test_exact_subspan_in_native_unit(records):
    source, passage = records
    assert resolve_passage(FIXTURE, source, passage) == passage["excerpt"]
    passage.update(excerpt="sealed")
    passage["locator"].update(start=2, end=8)
    assert resolve_passage(FIXTURE, source, passage) == "sealed"


def test_mutated_original_is_rejected_even_when_excerpt_survives(tmp_path, records):
    source, passage = records
    (tmp_path / source["path"]).write_bytes((FIXTURE / source["path"]).read_bytes() + b"\n")
    with pytest.raises(ValueError, match="digest"):
        resolve_passage(tmp_path, source, passage)


@pytest.mark.parametrize("bad", ["unit", "range", "negative", "excerpt", "version", "wrong_format", "two_units"])
def test_invalid_locator_or_binding(records, bad):
    source, passage = records
    loc = passage["locator"]
    if bad == "unit":
        loc.update({"page": 2} if "page" in loc else {"element_id": "absent"})
    elif bad == "range":
        loc.update(start=1, end=loc["end"] + 1)
    elif bad == "negative":
        loc["start"] = -1
    elif bad == "excerpt":
        passage["excerpt"] = passage["excerpt"].swapcase()
    elif bad == "version":
        source["version"] += 1
    elif bad == "wrong_format":
        source["media_type"] = "text/html" if "page" in loc else "application/pdf"
    else:
        loc.update(element_id="inspection", page=1)
    with pytest.raises((ValueError, ValidationError)):
        resolve_passage(FIXTURE, source, passage)


def test_duplicate_html_id_and_path_escape(tmp_path):
    source, passage, _ = json.loads((FIXTURE / "records.json").read_bytes())
    raw = b'<p id="inspection">A sealed parcel requires inspection.</p>' * 2
    root = tmp_path / "originals"
    root.mkdir()
    path = root / source["path"]
    path.write_bytes(raw)
    source["sha256"] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError, match="exactly one"):
        resolve_passage(root, source, passage)
    outside = path.rename(tmp_path / "outside.html")
    path.symlink_to(outside)
    with pytest.raises(ValueError, match="outside source root"):
        resolve_passage(root, source, passage)
    source["path"] = "../outside.html"
    with pytest.raises(ValueError, match="relative"):
        resolve_passage(root, source, passage)


def test_xml_text_unit_and_explicit_html_encoding(tmp_path):
    source, passage, _ = json.loads((FIXTURE / "records.json").read_bytes())
    for media, unit, raw in (
        ("application/xml", {"xml_element": "BODY"}, "<ARTICLE><BODY>Le <b>régime</b>.</BODY></ARTICLE>"),
        ("text/html", {"element_id": "p"}, '<p id="p">Le régime.</p>'),
    ):
        content = raw.encode()
        (tmp_path / "edition").write_bytes(content)
        source.update(media_type=media, path="edition", sha256=hashlib.sha256(content).hexdigest())
        if media == "text/html":
            source["html_encoding"] = "utf-8"
        passage.update(locator={**unit, "start": 3, "end": 9}, excerpt="régime")
        assert resolve_passage(tmp_path, source, passage) == "régime"


@pytest.mark.parametrize("raw", [
    b"<ARTICLE><BODY>x</BODY><BODY>x</BODY></ARTICLE>",
    b'<!DOCTYPE ARTICLE [<!ENTITY note "x">]><ARTICLE><BODY>&note;</BODY></ARTICLE>',
    b"<ARTICLE/>",
])
def test_xml_rejects_ambiguous_or_unsupported_text_units(tmp_path, raw):
    source, passage, _ = json.loads((FIXTURE / "records.json").read_bytes())
    (tmp_path / "article.xml").write_bytes(raw)
    source.update(media_type="application/xml", path="article.xml", sha256=hashlib.sha256(raw).hexdigest())
    passage.update(locator={"xml_element": "BODY", "start": 0, "end": 1}, excerpt="x")
    with pytest.raises(ValueError):
        resolve_passage(tmp_path, source, passage)
