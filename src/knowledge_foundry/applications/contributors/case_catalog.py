"""Foundry vocabulary and case lineage, projected from immutable rf-2 releases."""

from knowledge_foundry.reasoning_foundry.contracts import record_key
from knowledge_foundry.shared.hashing import stable_hash


CASE_CATALOG_FORMAT = "foundry-cases-1"


def project_cases(rows, lineage, lot, *, prefix="", parent_field="variant_of"):
    """Keep provenance on the rf-2 record while naming its projection as a case."""
    domains = {record_key(row): row for row in rows
               if row["kind"] == "typology" and row["dimension"] == "family"}
    cases = {record_key(row): row for row in rows if row["kind"] == "scenario"}
    links = {item["scenario"]: item for item in lineage if item["scenario"] in cases}
    out = {"format": CASE_CATALOG_FORMAT, "domains": [], "cases": []}
    for pin, row in sorted(cases.items()):
        entry = links.get(pin, {})
        parent = entry.get(parent_field)
        digest = stable_hash(row)
        if entry.get("sha256", digest) != digest:
            raise ValueError(f"Empreinte de lignée incorrecte · {pin}")
        if parent:
            parent_entry = links.get(parent, {})
            if (parent == pin or parent not in cases or cases[parent]["group"] != row["group"]
                    or not parent_entry or parent_entry.get(parent_field)
                    or entry.get("split", entry.get("affectation")) !=
                    parent_entry.get("split", parent_entry.get("affectation"))):
                raise ValueError(f"Cas de base incohérent · {pin}")
        out["cases"].append({
            "kind": "case", "pin": prefix + pin,
            "domains": [prefix + tag for tag in row["typology"] if tag in domains],
            "group": row["group"], "variant_of": prefix + parent if parent else None,
            "origin": {"lot": lot, "pin": pin, "sha256": digest},
        })
    used_domains = {tag for case in out["cases"] for tag in case["domains"]}
    out["domains"] = [
        {"kind": "domain", "pin": prefix + pin, "label": row["label"]}
        for pin, row in sorted(domains.items()) if prefix + pin in used_domains
    ]
    return out


def visible_cases(catalog, pins):
    """Do not publish lineage metadata for records outside the visible inventory."""
    return {
        "format": catalog["format"],
        "domains": [row for row in catalog["domains"] if row["pin"] in pins],
        "cases": [
            row | {"domains": [key for key in row["domains"] if key in pins],
                   "variant_of": row["variant_of"] if row["variant_of"] in pins else None}
            for row in catalog["cases"] if row["pin"] in pins
        ],
    }


def check_case_catalog(catalog, rows, lot, *, prefix=""):
    """Validate a case-catalog artifact pinned by a release before using its lineage."""
    lineage = []
    for case in catalog["cases"]:
        parent = case["variant_of"]
        if parent and not parent.startswith(prefix):
            raise ValueError(f"Cas de base hors catalogue · {case['pin']}")
        lineage.append({
            "scenario": case["origin"]["pin"], "sha256": case["origin"]["sha256"],
            "variant_of": parent.removeprefix(prefix) if parent else None,
        })
    if project_cases(rows, lineage, lot, prefix=prefix) != catalog:
        raise ValueError("Catalogue des cas incompatible avec les versions publiées.")
    return catalog
