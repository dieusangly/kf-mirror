"""Browse an independently released catalog alongside the writable Contributors workspace."""
from contextlib import closing
import json
import sqlite3

from knowledge_foundry.reasoning_foundry.contracts import check_pins, dependencies, record_key
from knowledge_foundry.shared.hashing import stable_hash

from .foundry import Foundry, catalog_entry
from .foundry_catalog import CANDIDATE, read_catalog, read_typology_candidates


FISCAL_RUN = "20261207-t3-001"
FISCAL_BROWSE_SHA256 = "7e108dd2389fdf86088132269088d00296c99f9f37b13839cafb747a327dc2f7"
FISCAL_PREFIX = "fiscal/"


def fiscal_browse_records(runs, candidates):
    run = runs / "tax-law" / FISCAL_RUN
    if not run.exists():
        return {}
    folder = run / "catalog/releases/expansion"
    release = json.loads((folder / "release.json").read_bytes())
    if stable_hash(release) != FISCAL_BROWSE_SHA256:
        raise ValueError("Empreinte incorrecte de la version de consultation fiscale.")

    # The browse release references seed typologies as well as rows from controlled intake.
    # Read only exact published pins. Account IDs and grants belong to the live workspace.
    pins = release["records"]
    index = {record_key(row): row for row in candidates if record_key(row) in pins}
    uri = (folder / "contributors.sqlite3").resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        for pin in pins:
            if pin in index:
                continue
            result = db.execute("SELECT body FROM rf_records WHERE pin=?", (pin,)).fetchone()
            if result is None:
                raise ValueError(f"Version fiscale absente du catalogue · {pin}")
            index[pin] = json.loads(result[0])
    check_pins(pins, index)
    return index


class PublishedCatalogFoundry(Foundry):
    """Expose the fiscal release for reading under the existing internal grant."""

    def __init__(self, *args, published, **kwargs):
        super().__init__(*args, **kwargs)
        self.published = published

    def summary(self, user):
        summary = super().summary(user)
        summary["typology_candidates"] = [
            row for row in summary["typology_candidates"] if record_key(row) not in self.published
        ]
        summary["records"].extend(
            catalog_entry(pin, row, prefix=FISCAL_PREFIX) for pin, row in self.published.items()
        )
        return summary

    def record(self, user, key):
        if not key.startswith(FISCAL_PREFIX):
            return super().record(user, key)
        if not self.store.permitted(user):
            raise PermissionError("Habilitation documentaire requise.")
        row = self.published[key.removeprefix(FISCAL_PREFIX)]
        return {
            "record": row, "links": sorted({FISCAL_PREFIX + pin for pin, _ in dependencies(row)
                                           if pin in self.published}),
            "decisions": [], "trajectory": None, "findings": [], "observations": [],
            "observations_recorded": False, "disposition": None,
        }


def installed_foundry(root, store, public_origin):
    runs = root / "artifacts/reasoning-foundry"
    if not (runs / CANDIDATE / "manifest.json").is_file():
        return None
    if public_origin:
        # Keep shared deployments opt-in through an already configured Foundry store.
        with closing(sqlite3.connect(store.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rf_workspace'").fetchone():
                return None
    rows, base, dispositions, observations = read_catalog(root)
    candidates = read_typology_candidates(root)
    published = {} if public_origin else fiscal_browse_records(runs, candidates)
    return PublishedCatalogFoundry(store, rows, base, root, dispositions, observations,
                                   typology_candidates=candidates, published=published)
