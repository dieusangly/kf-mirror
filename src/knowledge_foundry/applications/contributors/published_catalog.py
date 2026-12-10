"""Browse an independently released catalog alongside the writable Contributors workspace."""
from contextlib import closing
from hashlib import sha256
import json
import sqlite3

from knowledge_foundry.reasoning_foundry.contracts import check_pins, dependencies, record_key
from knowledge_foundry.shared.hashing import stable_hash

from .case_catalog import check_case_catalog, project_cases, visible_cases
from .foundry import Foundry, catalog_entry
from .foundry_catalog import CANDIDATE, read_b3_case_lineage, read_catalog, read_typology_candidates


FISCAL_RUN = "20261207-t3-001"
FISCAL_BROWSE_SHA256 = "7e108dd2389fdf86088132269088d00296c99f9f37b13839cafb747a327dc2f7"
FISCAL_PREFIX = "fiscal/"
FISCAL_MANIFEST_SHA256 = "5831e17b28217365a179a9bda9ebed5c76ebd47b836b0102019735d85902c555"
B3_RUN = "20261129-dossiers-001"


def _fiscal_run_path(runs):
    archived = runs.parent / "archive" / "reasoning-foundry" / FISCAL_RUN
    return archived if archived.is_dir() else runs / "tax-law" / FISCAL_RUN


def fiscal_browse_records(runs, candidates):
    run = _fiscal_run_path(runs)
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


def _fiscal_review_files(runs):
    folder = _fiscal_run_path(runs)
    raw = (folder / "manifest.json").read_bytes()
    if sha256(raw).hexdigest() != FISCAL_MANIFEST_SHA256:
        raise ValueError("Empreinte incorrecte du manifeste T3.")
    files = json.loads(raw)["files"]

    def read(name):
        raw = (folder / name).read_bytes()
        if sha256(raw).hexdigest() != files[name]:
            raise ValueError(f"Empreinte incorrecte du lot T3 · {name}")
        return json.loads(raw)

    return read, files


def fiscal_review_records(runs, published):
    if not published:
        return {}, {}
    read, _ = _fiscal_review_files(runs)
    # The cumulative reviewer release adds only nonsealed references to browse.
    pins = read("review/releases/expansion/release.json")["records"]
    references = {record_key(row): row for row in read("review/references.json")}
    check_pins(pins, published | references)
    if references.keys() != pins.keys() - published.keys():
        raise ValueError("Périmètre des réponses T3 incohérent.")
    reviews = {}
    for phase in ("pilot", "expansion"):
        for review in read(f"review/releases/{phase}/reviews.json"):
            if (review["target"] in references and review["decision"] == "accepted"
                    and review["role"] == "independent_reviewer"):
                reviews[review["target"]] = review
    scenarios = {pin for pin, row in published.items() if row["kind"] == "scenario"}
    if (reviews.keys() != references.keys() or len(references) != len(scenarios)
            or {r["scenario"] for r in references.values()} != scenarios):
        raise ValueError("Lien de relecture T3 incomplet.")
    return references, reviews


def retained_case_catalog(root, rows, base, published):
    """Build the case catalog from the same releases as the authenticated application."""
    b3 = project_cases([row for row in rows if record_key(row) in base["records"]],
                       read_b3_case_lineage(root), B3_RUN, parent_field="parent")
    if published:
        runs = root / "artifacts/reasoning-foundry"
        read, files = _fiscal_review_files(runs)
        if "case-catalog.json" in files:
            fiscal = check_case_catalog(read("case-catalog.json"), list(published.values()), FISCAL_RUN,
                                        prefix=FISCAL_PREFIX)
        else:
            lineage = read("split-manifest.json")["lineage"]
            fiscal = project_cases(list(published.values()), lineage, FISCAL_RUN, prefix=FISCAL_PREFIX)
        b3["domains"].extend(fiscal["domains"])
        b3["cases"].extend(fiscal["cases"])
    return b3


class PublishedCatalogFoundry(Foundry):
    """Serve the retained documentary answer and bind demo feedback to its version."""

    def __init__(self, *args, published, reviewed, reviews, case_catalog=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.published = published
        self.reviewed = reviewed
        self.reviews = reviews
        self.case_catalog = case_catalog
        self.fiscal_answers = {row["scenario"]: pin for pin, row in reviewed.items()}
        self.b3_answers = {d["reference"] for d in self.dispositions.values()}

    @staticmethod
    def is_answer_reviewer(db, user):
        return db.execute(
            "SELECT 1 FROM rf_grants WHERE user_id=? AND role IN ('expert', 'independent_reviewer')", (user["id"],)
        ).fetchone() is not None

    def published_link(self, db, user, key, field, category):
        if not key.startswith(FISCAL_PREFIX):
            if key not in self.b3_answers or field != "targets" or category not in (
                "positive_review", "negative_review", "scenario_correction"
            ):
                return None
            if not self.is_answer_reviewer(db, user):
                raise PermissionError("Avis sur la réponse réservé aux experts et relecteurs habilités.")
            return "reference", {"lot": B3_RUN, "sha256": stable_hash(self.store.seed._rows[key])}
        pin = key.removeprefix(FISCAL_PREFIX)
        if field == "typology":
            row = self.published.get(pin)
            if row is None or row["kind"] != "typology":
                return None
        elif field == "targets" and category in (
            "positive_review", "negative_review", "scenario_correction"
        ):
            if not self.is_answer_reviewer(db, user):
                raise PermissionError("Avis fiscal réservé aux experts et relecteurs habilités.")
            row = self.published.get(pin) or self.reviewed.get(pin)
            if row is None or row["kind"] not in ("scenario", "reference"):
                return None
        else:
            return None
        return row["kind"], {"lot": FISCAL_RUN, "sha256": stable_hash(row)}

    def summary(self, user):
        summary = super().summary(user)
        summary["typology_candidates"] = [
            row for row in summary["typology_candidates"] if record_key(row) not in self.published
        ]
        with closing(sqlite3.connect(self.store.path)) as db:
            reviewer = self.is_answer_reviewer(db, user)
        summary["answer_feedback"] = reviewer
        for pin, row in self.published.items():
            summary["records"].append(catalog_entry(pin, row, prefix=FISCAL_PREFIX))
        if reviewer:
            for pin, row in self.reviewed.items():
                entry = catalog_entry(pin, row, prefix=FISCAL_PREFIX)
                entry["scenario"] = FISCAL_PREFIX + row["scenario"]
                entry["typology"] = [FISCAL_PREFIX + k for k in self.published[row["scenario"]]["typology"]]
                summary["records"].append(entry)
        if self.case_catalog is not None:
            summary["case_catalog"] = visible_cases(self.case_catalog, {row["pin"] for row in summary["records"]})
        return summary

    def record(self, user, key):
        if key in self.dispositions:
            dossier = self.dispositions[key]
            with self.store.session(user) as (_, session):
                row = session.get(key)
                pin = dossier["reference"]
                # Only authenticated Production reviews of this exact reference count.
                reviews = (session.get(k) for k in session._review_decisions)
                expert_validation = next((r for r in reviews if
                    r["target"] == pin and r["role"] == "expert" and r["mode"] == "production"
                    and r["decision"] == "accepted" and f"{r['id']}@{r['version'] + 1}" not in session._rows
                ), None)
                return {
                    "record": row, "links": sorted({dep for dep, _ in dependencies(row)}),
                    "answer": session.get(pin), "answer_review": session.get(dossier["revue"]),
                    "answer_lot": B3_RUN, "expert_validation": expert_validation,
                    "disposition": dossier,
                }
        if not key.startswith(FISCAL_PREFIX):
            return super().record(user, key)
        if not self.store.permitted(user):
            raise PermissionError("Habilitation documentaire requise.")
        pin = key.removeprefix(FISCAL_PREFIX)
        with closing(sqlite3.connect(self.store.path)) as db:
            reviewer = self.is_answer_reviewer(db, user)
        visible = self.published | self.reviewed if reviewer else self.published
        row = visible[pin]
        answer_pin = self.fiscal_answers.get(pin)
        item = {
            "record": row, "links": sorted({FISCAL_PREFIX + dep for dep, _ in dependencies(row)
                                           if dep in visible}),
            "reviewer_access_required": bool(answer_pin and not reviewer),
        }
        if reviewer and answer_pin:
            item.update(answer=self.reviewed[answer_pin], answer_review=self.reviews[answer_pin],
                        answer_lot=FISCAL_RUN)
        return item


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
    reviewed, reviews = fiscal_review_records(runs, published)
    case_catalog = retained_case_catalog(root, rows, base, published)
    return PublishedCatalogFoundry(store, rows, base, root, dispositions, observations,
                                   typology_candidates=candidates, published=published, reviewed=reviewed,
                                   reviews=reviews, case_catalog=case_catalog)
