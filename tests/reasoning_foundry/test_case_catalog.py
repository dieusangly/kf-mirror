from copy import deepcopy

import pytest

from knowledge_foundry.applications.contributors.case_catalog import check_case_catalog, project_cases, visible_cases
from knowledge_foundry.shared.hashing import stable_hash


def test_case_catalog_preserves_versions_and_explicit_variant_links():
    domain = {"kind": "typology", "dimension": "family", "id": "tax", "version": 1, "label": "Droit fiscal"}
    base = {"kind": "scenario", "id": "base", "version": 2, "group": "test-group", "typology": ["tax@1"]}
    first = base | {"id": "first", "version": 1}
    second = base | {"id": "second", "version": 1}
    standalone = base | {"id": "standalone", "version": 1, "group": "other-group"}
    rows = [domain, base, first, second, standalone]
    source = deepcopy(rows)
    lineage = [
        {"scenario": "base@2", "variant_of": None, "split": "dev"},
        {"scenario": "first@1", "variant_of": "base@2", "split": "dev"},
        {"scenario": "second@1", "variant_of": "base@2", "split": "dev"},
        {"scenario": "sealed@1", "variant_of": None, "split": "test"},
    ]
    catalog = project_cases(rows, lineage, "release", prefix="fiscal/")
    assert rows == source
    assert catalog["domains"] == [{"kind": "domain", "pin": "fiscal/tax@1", "label": "Droit fiscal"}]
    cases = {item["pin"]: item for item in catalog["cases"]}
    assert set(cases) == {"fiscal/base@2", "fiscal/first@1", "fiscal/second@1", "fiscal/standalone@1"}
    assert cases["fiscal/first@1"] == {
        "kind": "case", "pin": "fiscal/first@1", "domains": ["fiscal/tax@1"], "group": "test-group",
        "variant_of": "fiscal/base@2",
        "origin": {"lot": "release", "pin": "first@1", "sha256": stable_hash(first)},
    }
    assert cases["fiscal/second@1"]["variant_of"] == "fiscal/base@2"
    assert cases["fiscal/standalone@1"]["variant_of"] is None
    assert visible_cases(catalog, {"fiscal/first@1"})["cases"][0]["variant_of"] is None
    assert check_case_catalog(catalog, rows, "release", prefix="fiscal/") == catalog
    cases["fiscal/first@1"]["origin"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Empreinte"):
        check_case_catalog(catalog, rows, "release", prefix="fiscal/")
    lineage[2]["split"] = "train"
    with pytest.raises(ValueError, match="Cas de base incohérent"):
        project_cases(rows, lineage, "release", prefix="fiscal/")
