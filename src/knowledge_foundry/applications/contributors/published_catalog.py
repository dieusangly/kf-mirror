"""Browse an independently released catalog alongside the writable Contributors workspace."""
from contextlib import closing
from hashlib import sha256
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


T4_RUN = "20261208-t4-001"
T4_MANIFEST_SHA256 = "f9292205c608e9b2db11b694ac32dec25a7c0d0b45dd17575c2c4b5af8dcad05"


def fiscal_review_records(runs, published):
    folder = runs / "tax-law" / T4_RUN
    if not published or not folder.exists():
        return {}, {}
    manifest_bytes = (folder / "manifest.json").read_bytes()
    if sha256(manifest_bytes).hexdigest() != T4_MANIFEST_SHA256:
        raise ValueError("Empreinte incorrecte du manifeste de revue fiscale.")
    manifest = json.loads(manifest_bytes)

    def read(name):
        data = (folder / name).read_bytes()
        if sha256(data).hexdigest() != manifest["files"][name]:
            raise ValueError(f"Empreinte incorrecte du lot de revue fiscale · {name}")
        return json.loads(data)

    pairs = manifest["pairs"]
    traces = read("trajectories.json")
    judgments = read("judgments.json")
    capability = read("capability.json")
    if any(s not in published or published[s]["kind"] != "scenario" for s in pairs):
        raise ValueError("Scénario de revue absent du catalogue fiscal.")
    return {**traces, **judgments, record_key(capability): capability}, pairs


class PublishedCatalogFoundry(Foundry):
    """Expose the fiscal release and bind demo feedback to immutable published versions."""

    def __init__(self, *args, published, reviewed, pairs, **kwargs):
        super().__init__(*args, **kwargs)
        self.published = published
        self.reviewed = reviewed
        self.pairs = pairs
        self.arms = {pin: arm for pair in pairs.values() for arm, pin in pair.items()}
        self.findings = {row["trajectory"]: row for row in reviewed.values() if row["kind"] == "judgment"}

    @staticmethod
    def is_fiscal_reviewer(db, user):
        return db.execute(
            "SELECT 1 FROM rf_grants WHERE user_id=? AND role IN ('expert', 'independent_reviewer')", (user["id"],)
        ).fetchone() is not None

    def published_link(self, db, user, key, field, category):
        if not key.startswith(FISCAL_PREFIX):
            return None
        pin = key.removeprefix(FISCAL_PREFIX)
        if field == "typology":
            row = self.published.get(pin)
            if row is None or row["kind"] != "typology":
                return None
        elif field == "targets" and category in (
            "positive_review", "negative_review", "scenario_correction", "trajectory_correction"
        ):
            if not self.is_fiscal_reviewer(db, user):
                raise PermissionError("Avis fiscal réservé aux experts et relecteurs habilités.")
            row = self.published.get(pin) or self.reviewed.get(pin)
            if row is None or row["kind"] not in ("scenario", "trajectory"):
                return None
        else:
            return None
        return row["kind"], {"lot": T4_RUN if pin in self.reviewed else FISCAL_RUN, "sha256": stable_hash(row)}

    def summary(self, user):
        summary = super().summary(user)
        summary["typology_candidates"] = [
            row for row in summary["typology_candidates"] if record_key(row) not in self.published
        ]
        with closing(sqlite3.connect(self.store.path)) as db:
            reviewer = self.is_fiscal_reviewer(db, user)
        summary["fiscal_feedback"] = reviewer
        for pin, row in self.published.items():
            entry = catalog_entry(pin, row, prefix=FISCAL_PREFIX)
            if row["kind"] == "scenario":
                entry["has_pair"] = pin in self.pairs
            if reviewer and pin in self.pairs:
                entry["trajectory_count"] = len(self.pairs[pin])
            summary["records"].append(entry)
        if reviewer:
            for pin, row in self.reviewed.items():
                entry = catalog_entry(pin, row, prefix=FISCAL_PREFIX)
                trace = self.reviewed.get(row.get("trajectory"), row)
                if scenario := trace.get("scenario"):
                    entry["scenario"] = FISCAL_PREFIX + scenario
                    entry["typology"] = [FISCAL_PREFIX + k for k in self.published[scenario]["typology"]]
                    entry["arm"] = self.arms[record_key(trace)]
                summary["records"].append(entry)
        return summary

    def record(self, user, key):
        if not key.startswith(FISCAL_PREFIX):
            return super().record(user, key)
        if not self.store.permitted(user):
            raise PermissionError("Habilitation documentaire requise.")
        pin = key.removeprefix(FISCAL_PREFIX)
        reviewer = False
        is_scenario = self.published.get(pin, {}).get("kind") == "scenario"
        if self.reviewed and (pin in self.reviewed or is_scenario):
            with closing(sqlite3.connect(self.store.path)) as db:
                reviewer = self.is_fiscal_reviewer(db, user)
        visible = self.published | self.reviewed if reviewer else self.published
        row = visible[pin]
        traces = [k for k in self.pairs.get(pin, {}).values() if k in visible]
        return {
            "record": row, "links": sorted({FISCAL_PREFIX + dep for dep, _ in dependencies(row)
                                           if dep in visible}),
            "reasoning_trajectories": traces,
            "reviewer_access_required": bool(self.reviewed and is_scenario and not reviewer),
            "decisions": [], "trajectory": row if row["kind"] == "trajectory" else None,
            "findings": [self.findings[pin]] if pin in self.findings else [], "observations": [],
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
    reviewed, pairs = fiscal_review_records(runs, published)
    return PublishedCatalogFoundry(store, rows, base, root, dispositions, observations,
                                   typology_candidates=candidates, published=published, reviewed=reviewed, pairs=pairs)
