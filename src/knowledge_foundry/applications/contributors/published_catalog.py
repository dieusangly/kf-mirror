"""Browse an independently released catalog alongside the writable Contributors workspace."""
from contextlib import closing
import sqlite3

from knowledge_foundry.reasoning_foundry.contracts import dependencies
from knowledge_foundry.reasoning_foundry.extensions import RIGHTS, envelope
from knowledge_foundry.shared.hashing import stable_hash

from .case_catalog import visible_cases
from .case_edition import read_training_edition
from .foundry import Foundry, catalog_entry


# The archived Pilot 1 exporter imports this name.
CASE_EDITION_SHA256 = "6fe771e756510b99a1767d21b563a4a8b1477bb415c7f67e9e9ba6e16ba161c9"

FISCAL_PREFIX = "fiscal/"
PILOT = "tax-law-pilot-4"
SOURCE_EDITION = "20261229-t1-migration-001"
EXPLANATION_EDITION = "20261229-t2-explanations-001"
CASE_EDITION = "20261229-t3-export-001"
TRAINING_MANIFEST_SHA256 = "0a270b6ce68dc4e21205f9f41e5cd283f01bc0335d610aaf99ac095248a7d0f7"
# Trial D retained the original P2 case identifiers and replaced the explanations.
# One easy case, an intermediate base and variant, and a difficult case per subject.
CASE_SELECTION = {
    "P2-MF-01.1@1": "Assujettissement de la société mère",
    "P2-MF-12.2@1": "Quote-part à l’entrée de la distributrice dans le groupe",
    "P2-MF-12.5@1": "Quote-part après deux exercices d’intégration",
    "P2-MF-09.4@1": "Calculer la fraction éligible des dividendes",
    "P2-CH-03.1@1": "Provision non comptabilisée",
    "P2-CH-07.2@1": "Plafond d’amortissement d’un véhicule à 160 g/km",
    "P2-CH-07.5@1": "Plafond d’amortissement d’un véhicule à 161 g/km",
    "P2-CH-11.4@1": "Ventiler les frais d’acquisition de participations",
    "P2-DF-01.1@1": "Report en avant du déficit fiscal",
    "P2-DF-12.2@1": "Plafond du report arrière en groupe fiscal",
    "P2-DF-12.5@1": "Report arrière en groupe fiscal sous le plafond",
    "P2-DF-09.4@1": "Conditions de l’agrément de transfert des déficits",
    "P2-TV-03.1@1": "Droit à déduction en l’absence de facture",
    "P2-TV-10.2@1": "Régularisation annuelle au seuil de variation",
    "P2-TV-10.5@1": "Régularisation annuelle au-delà du seuil",
    "P2-TV-07.4@2": "Calculer le prorata annuel de taxation",
    "P2-PF-02.1@1": "Avis de vérification et droit au conseil",
    "P2-PF-09.2@1": "Régularisation dans le délai de mise en demeure",
    "P2-PF-09.5@1": "Régularisation après le délai de mise en demeure",
    "P2-PF-12.4@1": "Délai de reprise et portée de son interruption",
}


def installed_case_edition(runs):
    pilot = runs / PILOT
    folder = pilot / CASE_EDITION
    if folder.is_dir():
        return read_training_edition(folder, TRAINING_MANIFEST_SHA256, pilot / SOURCE_EDITION,
                                     pilot / EXPLANATION_EDITION, CASE_SELECTION, prefix=FISCAL_PREFIX)
    return None


class PublishedCatalogFoundry(Foundry):
    """Serve the retained documentary answer and bind demo feedback to its version."""

    def __init__(self, *args, edition, **kwargs):
        super().__init__(*args, **kwargs)
        self.explanations = edition.explanations
        self.published = edition.published
        self.reviewed = edition.answers
        self.reviews = edition.decisions
        self.case_catalog = edition.catalog
        self.fiscal_answers = {row["scenario"]: pin for pin, row in self.reviewed.items()}

    def can_read_answers(self, db, user):
        return self.store.account_access or db.execute(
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
            "positive_review", "negative_review", "scenario_correction"
        ):
            if not self.can_read_answers(db, user):
                raise PermissionError("Avis fiscal réservé aux experts et relecteurs habilités.")
            row = self.published.get(pin) or self.reviewed.get(pin)
            if row is None or row["kind"] not in ("scenario", "reference"):
                return None
        else:
            return None
        return row["kind"], {"lot": CASE_EDITION, "sha256": stable_hash(row)}

    def summary(self, user):
        summary = super().summary(user)
        with closing(sqlite3.connect(self.store.path)) as db:
            reviewer = self.can_read_answers(db, user)
        summary["answer_feedback"] = reviewer
        summary["consultation_label"] = "Pilot 4"
        for pin, row in self.published.items():
            summary["records"].append(catalog_entry(pin, row, prefix=FISCAL_PREFIX))
        if reviewer:
            for pin, row in self.reviewed.items():
                entry = catalog_entry(pin, row, prefix=FISCAL_PREFIX)
                entry["scenario"] = FISCAL_PREFIX + row["scenario"]
                entry["typology"] = [FISCAL_PREFIX + k for k in self.published[row["scenario"]]["typology"]]
                summary["records"].append(entry)
        summary["case_catalog"] = visible_cases(self.case_catalog, {row["pin"] for row in summary["records"]})
        return summary

    def record(self, user, key):
        if not key.startswith(FISCAL_PREFIX):
            return super().record(user, key)
        if not self.store.permitted(user):
            raise PermissionError("Habilitation documentaire requise.")
        pin = key.removeprefix(FISCAL_PREFIX)
        with closing(sqlite3.connect(self.store.path)) as db:
            reviewer = self.can_read_answers(db, user)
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
                        answer_lot=CASE_EDITION)
            item["explanation"] = self.explanations[pin]
        return item


def installed_foundry(root, store, public_origin, *, account_access=False):
    if public_origin:
        return None
    runs = root / "artifacts/reasoning-foundry"
    edition = installed_case_edition(runs)
    if edition is None:
        return None
    # The pinned edition stays separate from the writable workspace and its permissions.
    # Keep the existing empty workspace seed so accounts and receipts remain usable.
    base = envelope(
        "release", "consultation-fiscale", "Reasoning Foundry", RIGHTS,
        records={}, inputs={}, base=None, reviews=[], judgments=[],
        rights_decision="Ingénierie et revue documentaires internes",
        authorized_by="Espace local de consultation", timestamp="2026-12-10T00:00:00Z",
        mode="production", use="engineering", supersessions=[], split_groups=[],
    )
    return PublishedCatalogFoundry(store, [], base, runs / PILOT / SOURCE_EDITION / "sources",
                                   edition=edition, account_access=account_access)
