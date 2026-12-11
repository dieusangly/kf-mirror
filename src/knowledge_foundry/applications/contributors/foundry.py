"""Authenticated, manual contribution intake and version-bound engineering releases."""

import base64
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from jsonschema import ValidationError
from lxml import etree, html
from knowledge_foundry.reasoning_foundry.contracts import (
    dependencies,
    duplicate_candidates,
    pin_records,
    record_key,
    validate_record,
)
from knowledge_foundry.reasoning_foundry.extensions import ORDER, REQUIRED, RIGHTS, REVIEW, VERIFY, envelope
from knowledge_foundry.reasoning_foundry.sources import original_bytes, xml_document
from knowledge_foundry.shared.hashing import stable_hash
from knowledge_foundry.storage.foundry import FoundryStore
from .submissions import choice, source_fields, text_field


def now():
    return datetime.now(timezone.utc).isoformat()


def identity(kind):
    return f"{kind}-{uuid4().hex}"


def catalog_entry(pin, row, *, prefix=""):
    label = next(
        (
            row[field]
            for field in ("label", "question", "statement", "edition", "meaning", "excerpt")
            if row.get(field)
        ),
        row.get("input", {}).get("task", pin),
    )
    entry = {
        "pin": prefix + pin,
        "kind": row["kind"],
        "label": label,
        "dimension": row.get("dimension"),
        "typology": row.get("typology", []),
    }
    if prefix:
        entry["typology"] = [prefix + key for key in entry["typology"]]
        entry["catalog_prefix"] = prefix
    if "difficulty_level" in row:
        entry["difficulty_level"] = row["difficulty_level"]
    return entry


def current_receipt(db, key):
    row = db.execute(
        """
        SELECT c.id,c.user_id,c.metadata,r.version,r.status
        FROM contributions c JOIN rf_receipts r ON c.id=r.contribution_id
        WHERE c.id=? ORDER BY r.version DESC LIMIT 1
    """,
        (key["id"],),
    ).fetchone()
    if row is None or row["version"] != key["version"]:
        raise ValueError("Version de contribution absente ou périmée.")
    return row, json.loads(row["metadata"])


def receipt_event(db, cid, version, status, user, reason):
    db.execute(
        "INSERT INTO rf_receipts VALUES (?,?,?,?,?,?)", (cid, version, status, user["id"], now(), reason)
    )
    return {"id": cid, "version": version, "status": status}


def create_receipt(db, user, owner, meta, content=None):
    cid = db.execute(
        """INSERT INTO contributions(kind,user_id,created_at,metadata,content)
                        VALUES('foundry',?,?,?,?)""",
        (owner, now(), json.dumps(meta), content),
    ).lastrowid
    status = "recorded" if meta["original_mode"] == "demonstration" else "submitted"
    return receipt_event(db, cid, 1, status, user, meta["rationale"])


def clearance(meta):
    if meta["sensitivity"] == "restricted" or meta["rights"]["status"] == "unresolved":
        raise PermissionError("Les droits et la confidentialité doivent être qualifiés.")


def attachment(fields):
    meta, content = source_fields(fields, file_suffixes={".pdf", ".htm", ".html", ".xml"})
    if content is not None:
        suffix = Path(meta["filename"]).suffix.lower()
        if suffix == ".pdf" and content.startswith(b"%PDF-") and b"%%EOF" in content[-1024:]:
            meta["media_type"] = "application/pdf"
        elif suffix in {".htm", ".html"} and content.lstrip().startswith(b"<"):
            try:
                doc = html.document_fromstring(
                    content.decode("utf-8-sig"), parser=html.HTMLParser(no_network=True)
                )
            except (etree.ParserError, UnicodeError) as error:
                raise ValueError("Le document HTML est illisible.") from error
            if doc.xpath("//script|//iframe|//object|//embed|//form"):
                raise ValueError("Fournir une édition HTML statique ou sa référence.")
            meta["media_type"] = "text/html"
        elif suffix == ".xml":
            xml_document(content)
            meta["media_type"] = "application/xml"
        else:
            raise ValueError("Une édition PDF, HTML ou XML lisible est requise.")
        meta["sha256"] = sha256(content).hexdigest()
    return meta, content


def submit(db, session, user, data, *, demonstration=False, published_link=None):
    if set(data) - {
        "category",
        "requested_change",
        "rationale",
        "targets",
        "inputs",
        "typology",
        "sensitivity",
        "rights_basis",
        "rights_status",
        "source",
    }:
        raise ValueError("Champs de contribution inattendus.")
    category = choice(data, "category", REQUIRED)
    scope = session.get(session._base)["records"]
    meta = {k: text_field(data, k, k, 4000) for k in ("requested_change", "rationale")}
    rights_status = choice(data, "rights_status", ("restricted", "unresolved"))
    rights_basis = text_field(
        data, "rights_basis", "Fondement des droits", 1000, required=rights_status != "unresolved"
    )
    meta.update(
        category=category,
        original_mode="demonstration" if demonstration else session.mode,
        rights={**RIGHTS, "basis": rights_basis or "Non renseigné au dépôt.", "status": rights_status},
        sensitivity=choice(data, "sensitivity", ("synthetic", "cleared", "restricted")),
    )
    published_links = {}
    kinds = {}
    for field in ("targets", "inputs", "typology"):
        values = data.get(field, [])
        if (not isinstance(values, list) or not all(isinstance(k, str) for k in values)
                or len(set(values)) != len(values)):
            raise ValueError("Lien absent, répété ou périmé · " + field)
        for key in values:
            match = published_link(key, field, category) if demonstration and published_link else None
            if key in scope:
                kinds[key] = session._rows[key]["kind"]
                if match is not None:
                    meta.setdefault("answer_versions", {})[key] = match[1]
            elif match is not None:
                kinds[key], published_links[key] = match
            else:
                raise ValueError("Lien absent, répété ou périmé · " + field)
        meta[field] = values
    if published_links:
        meta["published_links"] = published_links
    expected = {
        "knowledge_correction": ("model", "knowledge", "vocabulary"),
        "scenario_correction": ("scenario", "reference"),
        "trajectory_correction": ("trajectory",),
        "revised_source": ("source",),
    }
    if category in expected and (
        not meta["targets"]
        or any(kinds[k] not in expected[category] for k in meta["targets"])
    ):
        raise ValueError("La correction requiert la version exacte de sa cible.")
    if category == "revised_source" and len(meta["targets"]) != 1:
        raise ValueError("Préciser une seule édition remplacée.")
    if any(kinds[k] != "typology" for k in meta["typology"]):
        raise ValueError("Lien de typologie invalide.")
    content = None
    if "source" in data:
        if category not in {"new_source", "revised_source"}:
            raise ValueError("Dépôt documentaire hors catégorie.")
        meta["source"], content = attachment(data["source"])
        if not meta["source"]["version"]:
            raise ValueError("Préciser l’édition de la source.")
    if category in {"new_source", "revised_source"}:
        if "source" not in meta and not any(session._rows[k]["kind"] == "source" for k in meta["inputs"]):
            raise ValueError("Une édition ou une référence documentaire est requise.")
    elif category not in {"family", "topic", "category", "problem", "case"} and not meta["targets"]:
        raise ValueError("Une cible versionnée est requise.")
    return create_receipt(db, user, user["id"], meta, content)


class Foundry:
    def __init__(self, path, rows, base, originals, dispositions=(), observations=None, *, fixture=False,
                 typology_candidates=(), account_access=False):
        self.store = FoundryStore(path, rows, base, originals, account_access=account_access)
        self.dispositions = {d["scenario"]: d for d in dispositions}
        self.observations = observations or {}
        self.fixture = fixture
        self.typology_candidates = typology_candidates
        self.reserved = {
            k
            for d in dispositions
            if d["affectation"] == "evaluation"
            for k in [d["scenario"], d["reference"], d["trajectoire"], d["revue"], *d["jugements"]]
        }
        reserved_ids = {k.split("@")[0] for k in self.reserved}
        self.reserved.update(record_key(r) for r in rows if r["id"] in reserved_ids)

    def summary(self, user):
        with self.store.session(user) as (db, s):
            base = s.get(s._base)
            roles = s._grants[str(user["id"])]
            manager = "admission" in roles
            receipts = db.execute(
                """
                SELECT c.id,c.user_id,c.metadata,r.version,r.status,r.reason,r.occurred_at,u.display_name AS actor
                FROM contributions c JOIN rf_receipts r ON r.contribution_id=c.id JOIN users u ON u.id=r.actor
                WHERE ? OR c.user_id=? ORDER BY r.occurred_at DESC,r.version DESC
            """,
                (manager, user["id"]),
            ).fetchall()
            events = [dict(row) | {"metadata": json.loads(row["metadata"])} for row in receipts]
            operational = any(
                role in roles
                for role in ("authorize", "operator", "owner", "expert", "independent_reviewer", "release")
            )
            queue = (
                [
                    {
                        "pin": k,
                        "state": state,
                        "base": s._rows[k]["base"],
                        "contributions": s._rows[k]["contributions"],
                        "reviews": [
                            pin
                            for (pin,) in db.execute(
                                "SELECT review FROM rf_request_reviews WHERE request=?", (k,)
                            )
                            if s._rows[pin]["decision"] == "accepted"
                            and f"{s._rows[pin]['id']}@{s._rows[pin]['version']+1}" not in s._rows
                        ],
                        "stale": state in {"authorized", "running", "result_received"}
                        and s._rows[k]["base"] != s._base,
                        "needs_recheck": state in {"authorized", "running", "result_received"}
                        and s._rows[k]["base"] == s._base
                        and s._checked[k] != s._epoch,
                        "result": next(
                            (rk for rk, r in s._rows.items() if r["kind"] == "result" and r["request"] == k),
                            None,
                        ),
                    }
                    for k, state in s._states.items()
                ]
                if operational
                else []
            )
            catalog = [catalog_entry(pin, s._rows[pin]) for pin in base["records"]]
            released_ids = {s._rows[pin]["id"] for pin in base["records"]}
            return dict(
                mode=s.mode,
                base=s._base,
                base_sha256=stable_hash(base),
                fixture=self.fixture,
                roles=roles,
                categories=list(REQUIRED),
                routes=REQUIRED,
                operations=ORDER,
                records=catalog,
                typology_candidates=[r for r in self.typology_candidates if r["id"] not in released_ids],
                receipts=events,
                dispositions=list(self.dispositions.values()),
                queue=queue,
                events=s.history if operational else [],
                releases=[dict(r) for r in db.execute("SELECT * FROM rf_releases ORDER BY occurred_at")],
            )

    def document(self, user, cid):
        with self.store.session(user) as (db, s):
            row = db.execute(
                "SELECT user_id,metadata,content FROM contributions WHERE kind='foundry' AND id=?", (cid,)
            ).fetchone()
            if not row or (row["user_id"] != user["id"] and "admission" not in s._grants[str(user["id"])]):
                raise KeyError(cid)
            meta = json.loads(row["metadata"])
            if row["content"] is None:
                raise KeyError(cid)
            return meta["source"]["filename"], row["content"]

    def record(self, user, key):
        with self.store.session(user) as (db, s):
            row = s.get(key)
            if row["kind"] == "request":
                raise PermissionError("Utiliser l’export autorisé de la demande.")
            seed = self.store.seed
            roles = s._grants[str(user["id"])]
            can_review = bool(set(roles) & {
                "authorize", "operator", "owner", "expert", "independent_reviewer", "release",
            })
            if key not in seed._rows and key not in s._rows[s._base]["records"] and row["kind"] != "release":
                if not can_review:
                    raise PermissionError("Revue interne habilitée requise.")
                if row["kind"] in {"request", "contribution", "event"} and "operator" not in roles:
                    raise PermissionError("Accès opérateur requis.")
            dossier = self.dispositions.get(row.get("scenario", key))
            if dossier and key not in (dossier["scenario"], dossier["trajectoire"], dossier["reference"]):
                dossier = None
            trace_pin = key if row["kind"] == "trajectory" else dossier["trajectoire"] if dossier else None
            trace = s.get(trace_pin) if trace_pin else None
            if dossier:
                findings = [s.get(k) for k in dossier["jugements"] if s._rows[k]["trajectory"] == trace_pin]
            elif trace:
                findings = [
                    s.get(k) for k, j in s._rows.items()
                    if j["kind"] == "judgment" and j["trajectory"] == trace_pin
                    and (can_review or k in seed._rows or k in s._rows[s._base]["records"])
                ]
            else:
                findings = []
            decisions = []
            if row["kind"] == "result":
                decisions = [
                    s.get(pin)
                    for (pin,) in db.execute(
                        "SELECT review FROM rf_request_reviews WHERE request=?", (row["request"],)
                    )
                ]
            return {
                "record": row,
                "decisions": decisions,
                "trajectory": trace,
                "findings": findings,
                "links": sorted(set(k for k, _ in dependencies(row))),
                "observations": self.observations.get(trace_pin, []),
                "observations_recorded": trace_pin in self.observations,
                "disposition": dossier,
            }

    def published_link(self, db, user, key, field, category):
        return None

    def change(self, user, action, data, *, demonstration=False):
        try:
            with self.store.session(user, write=True) as (db, session):
                if demonstration:
                    if action == "submit":
                        return submit(
                            db, session, user, data, demonstration=True,
                            published_link=lambda key, field, category: self.published_link(db, user, key, field, category),
                        )
                    if action == "withdraw":
                        _, meta = current_receipt(db, data)
                        if meta["original_mode"] == "demonstration":
                            return self._receipt(db, session, user, action, data)
                    raise PermissionError("Action indisponible en démonstration.")
                return self._change(db, session, user, action, data)
        except (ValidationError, TypeError, KeyError, UnicodeError, RecursionError) as error:
            raise ValueError("Champs, identités ou contrat rf-2 invalides.") from error

    def _change(self, db, s, user, action, data):
        if action == "submit":
            return submit(db, s, user, data)
        if action == "mode":
            s.configure(user, choice(data, "mode", ("production", "demonstration")))
            return {"mode": s.mode}
        if action in {"promote", "qualify", "withdraw"}:
            return self._receipt(db, s, user, action, data)
        s._production()
        if action == "authorize":
            s._actor(user, "authorize")
            if data["base"] != s._base or data["budget"] != {"max_calls": 0, "max_cost_usd": 0}:
                raise ValueError("Base ou budget non autorisé.")
            if not data["operations"] or not data["required_review"]:
                raise ValueError("Opérations et revue requises.")
            if set(data["outputs"]).intersection(k.split("@")[0] for k in self.reserved):
                raise PermissionError("La version réservée et ses jugements sont conservés.")
            if set(data["operations"]) - {REVIEW, VERIFY} and self.reserved.intersection(data["inputs"]):
                raise PermissionError("Dossier réservé à l’évaluation.")
            if any(not set(s.get(k)["typology"]) <= set(data["inputs"]) for k in data["contributions"]):
                raise ValueError("La demande omet une association de typologie admise.")
            args = {
                k: data[k]
                for k in (
                    "contributions",
                    "inputs",
                    "outputs",
                    "operations",
                    "scope",
                    "rationale",
                    "exclusions",
                    "gaps",
                    "budget",
                    "access",
                    "required_review",
                )
            }
            key = s.authorize(user, identity("request"), **args)
            return {"request": key}
        key = data["request"]
        if action == "recheck":
            s.recheck(user, key)
        elif action == "export":
            return s.export_request(user, key)
        elif action == "bundle":
            request = s.export_request(user, key)
            rows = [s.get(k) for k in request["inputs"]]
            originals = {
                record_key(r): base64.b64encode(original_bytes(s._originals, r)).decode("ascii")
                for r in rows
                if r["kind"] == "source"
            }
            receipts = [s.get(k) for k in request["contributions"]]
            lineage = []
            for c in receipts:
                cid = int(c["id"].removeprefix("admission-"))
                meta = json.loads(
                    db.execute("SELECT metadata FROM contributions WHERE id=?", (cid,)).fetchone()[0]
                )
                ids = [cid] + ([meta["promotion_of"]["id"]] if "promotion_of" in meta else [])
                for rid in ids:
                    lineage.extend(
                        dict(r)
                        for r in db.execute(
                            "SELECT * FROM rf_receipts WHERE contribution_id=? ORDER BY version", (rid,)
                        )
                    )
            return dict(
                request=request, inputs=rows, originals=originals, contributions=receipts, lineage=lineage
            )
        elif action == "impact":
            s._running_request(user, key)
            changes = data["changes"]
            for row in changes:
                validate_record(row)
            if {r["id"]: r["kind"] for r in changes} != s.get(key)["output_kinds"]:
                raise ValueError("Impact hors du périmètre autorisé.")
            impact = s.impact(user, key, changes)
            return {"impact": impact, "impact_rationale": s.impact_rationale(user, key, impact["possible"])}
        elif action == "execution":
            s.execution(user, key, data["state"])
        elif action == "receive":
            result, changes = data["result"], data["changes"]
            if result["request"] != key or not changes and s.get(key)["outputs"]:
                raise ValueError("Résultat hors demande.")
            for row in changes:
                validate_record(row)
                if (
                    row["kind"] == "source"
                    or row["rights"]["status"] == "unresolved"
                    or not set(row["rights"]["allowed_uses"]) <= {"engineering", "review"}
                ):
                    raise ValueError("Éditions via admission uniquement. Usage interne requis.")
            registry = {
                row["id"]: row
                for row in (s._rows[k] for k in s._rows[s._base]["records"])
                if row["kind"] == "typology"
            }
            updated = [r for r in changes if r["kind"] == "typology"]
            registry.update((r["id"], r) for r in updated)
            if updated and any(
                set(ids) & {r["id"] for r in updated} for ids in duplicate_candidates(registry.values())
            ):
                raise ValueError("Typologie déjà présente.")
            return {"status": s.receive(user, result, changes)}
        elif action in {"review", "release"}:
            result = self._candidate(s, user, key)
            if action == "review":
                targets = set(result["changes"]).union(
                    *(result["impact"][k] for k in ("direct", "possible", "transitive"))
                )
                targets.update(s.get(key)["inputs"])
                if data["target"] not in targets:
                    raise ValueError("Cible hors du résultat.")
                prior = data.get("previous")
                rid = s.get(prior)["id"] if prior else identity("review")
                review = s.review(
                    user,
                    rid,
                    target=data["target"],
                    decision=data["decision"],
                    reason=data["reason"],
                    role=data["role"],
                    purpose=data.get("purpose", "review"),
                    previous=prior,
                )
                db.execute("INSERT INTO rf_request_reviews VALUES(?,?)", (key, review))
                return {"review": review}
            return self._release(db, s, user, result, data)
        else:
            raise ValueError("Action inconnue.")
        return {"request": key, "state": s._states[key]}

    @staticmethod
    def _candidate(s, user, key):
        # Reviews also respect the mode epoch, stale base and withdrawal controls.
        s._current(key)
        if s._checked[key] != s._epoch or s._states[key] != "result_received":
            raise ValueError("Une version reçue avec autorisation courante est requise.")
        return next(r for r in s._rows.values() if r["kind"] == "result" and r["request"] == key)

    def _release(self, db, s, user, result, data):
        actor = s._actor(user, "release")
        if set(data) != {"request", "reviews", "reason"}:
            raise ValueError("Seule la validation interne de ce résultat est disponible.")
        base = s.get(s._base)
        request = s.get(data["request"])
        resolved = {
            pin
            for key, state in s._states.items()
            if state == "released"
            for pin in s._rows[key]["contributions"]
        }
        for row in s._rows.values():
            if row["kind"] != "contribution" or row["category"] != "negative_review" or not row["eligible"]:
                continue
            pin = record_key(row)
            if (
                pin not in resolved
                and pin not in request["contributions"]
                and f"{row['id']}@{row['version']+1}" not in s._rows
                and set(row["targets"]).intersection(base["records"])
            ):
                raise ValueError("Une contestation admise attend sa décision sur la version visée.")
        selected = set(base["records"]) | set(result["changes"])
        for k in result["changes"]:
            row = s._rows[k]
            selected.discard(row.get("supersedes"))
            selected.update(
                dep
                for dep, _ in dependencies(row)
                if dep in request["inputs"] and s._rows[dep]["kind"] == "source"
            )
        for k in request["contributions"]:
            c = s.get(k)
            if c["category"] == "revised_source":
                for pin in selected.intersection(c["inputs"]):
                    if s._rows[pin].get("supersedes") in c["targets"]:
                        selected.discard(s._rows[pin]["supersedes"])
        release = envelope(
            "release",
            identity("release"),
            actor,
            RIGHTS,
            base=s._base,
            inputs=pin_records([result]),
            records=pin_records(s._rows[k] for k in selected),
            reviews=data["reviews"],
            judgments=sorted(k for k in selected if s._rows[k]["kind"] == "judgment"),
            rights_decision=text_field(data, "reason", "Autorisation interne", 2000),
            authorized_by=actor,
            timestamp=now(),
            mode="production",
            use="engineering",
            supersessions=sorted(set(base["records"]) - selected),
            split_groups=sorted({s._rows[k]["group"] for k in selected if s._rows[k]["kind"] == "scenario"}),
        )
        digest = s.release(user, data["request"], release)
        db.execute(
            "INSERT INTO rf_releases VALUES(?,?,?,?)",
            (s._base, data["request"], user["id"], release["timestamp"]),
        )
        return {"release": s._base, "sha256": digest}

    def _receipt(self, db, s, user, action, data):
        row, meta = current_receipt(db, data)
        cid, status = row["id"], row["status"]
        reason = text_field(data, "reason", "Motif", 2000)
        if action == "withdraw":
            if row["user_id"] != user["id"] and not user["admin"]:
                raise PermissionError("Retrait réservé à l’auteur ou à l’administration.")
            if status in {"withdrawn", "rejected", "no_action"}:
                raise ValueError("Contribution déjà close.")
            original = f"recorded-{cid}@1"
            if original in s._rows:
                s.qualify(user, original, "withdrawn", reason)
            if status == "admitted":
                s.qualify(user, f"admission-{cid}@1", "withdrawn", reason)
            return receipt_event(db, cid, row["version"] + 1, "withdrawn", user, reason)
        s._production()
        s._actor(user, "admission")
        if action == "promote":
            if (
                meta["original_mode"] != "demonstration"
                or status != "recorded"
                or meta.get("published_links")
                or db.execute("SELECT 1 FROM rf_promotions WHERE original=?", (cid,)).fetchone()
            ):
                raise ValueError("Promotion indisponible.")
            clearance(meta)
            if (
                not set(meta["targets"] + meta["inputs"] + meta["typology"])
                <= s._rows[s._base]["records"].keys()
            ):
                raise ValueError("La portée de la proposition a changé.")
            content = db.execute("SELECT content FROM contributions WHERE id=?", (cid,)).fetchone()[0]
            if content is not None and sha256(content).hexdigest() != meta["source"]["sha256"]:
                raise ValueError("Pièce jointe modifiée.")
            proposal = create_receipt(
                db,
                user,
                row["user_id"],
                meta
                | {
                    "original_mode": "production",
                    "promotion_of": {"id": cid, "version": row["version"]},
                    "promotion_reason": reason,
                },
                content,
            )
            db.execute("INSERT INTO rf_promotions VALUES(?,?)", (cid, proposal["id"]))
            return proposal
        if meta["original_mode"] != "production" or status not in {"submitted", "needs_clarification"}:
            raise ValueError("Proposition non qualifiable.")
        status = choice(data, "decision", ("admitted", "rejected", "no_action", "needs_clarification"))
        admission = {}
        if status == "admitted":
            clearance(meta)
            if meta["category"] == "no_action":
                raise ValueError("Clore le doublon sans travail.")
            if (
                not set(meta["targets"] + meta["inputs"] + meta["typology"])
                <= s._rows[s._base]["records"].keys()
            ):
                raise ValueError("Cibles périmées.")
            inputs = list(meta["inputs"])
            if "source" in meta:
                inputs.append(self._admit_source(db, s, cid, meta, data))
            payload = {
                k: meta[k]
                for k in ("category", "requested_change", "rationale", "targets", "typology", "sensitivity")
            }
            # Bind the qualified input version to the immutable SQLite receipt. The original
            # URL submission and any later capture keep their separate timestamps and hashes.
            original = None
            if previous := meta.get("promotion_of"):
                old_id = previous["id"]
                old_row, old_meta = current_receipt(db, previous)
                original = envelope(
                    "contribution",
                    f"recorded-{old_id}",
                    str(old_row["user_id"]),
                    old_meta["rights"],
                    **payload,
                    inputs=inputs,
                    submitter=str(old_row["user_id"]),
                    submitted_at=db.execute(
                        "SELECT created_at FROM contributions WHERE id=?", (old_id,)
                    ).fetchone()[0],
                    original_mode="demonstration",
                    admission="recorded",
                    eligible=False,
                    promotion_of=[],
                )
            qualified = envelope(
                "contribution",
                f"admission-{cid}",
                str(user["id"]),
                meta["rights"],
                **payload,
                submitter=str(row["user_id"]),
                submitted_at=now(),
                inputs=inputs,
                original_mode="production",
                admission="admitted",
                eligible=True,
                promotion_of=[record_key(original)] if original else [],
            )
            s.admit(qualified, original)
            admission = {"admission": record_key(qualified), "inputs": inputs}
        return receipt_event(db, cid, row["version"] + 1, status, user, reason) | admission

    def _admit_source(self, db, s, cid, meta, data):
        source = meta["source"]
        content = db.execute("SELECT content FROM contributions WHERE id=?", (cid,)).fetchone()[0]
        if content is None:
            capture, content = attachment(data.get("capture", {}))
            if (
                content is None
                or not source.get("version")
                or capture["version"] != source["version"]
                or capture["issuer"] != source["issuer"]
            ):
                raise ValueError("Fournir la copie locale de la même édition et du même éditeur.")
        else:
            capture = source
        digest = sha256(content).hexdigest()
        if digest != capture["sha256"]:
            raise ValueError("La pièce jointe a changé.")
        path = "uploads/" + digest
        edition = envelope(
            "source",
            f"edition-{cid}",
            str(cid),
            meta["rights"],
            edition=source["version"],
            publisher=source["issuer"],
            authority=text_field(data, "authority", "Autorité", 300),
            jurisdiction=text_field(data, "jurisdiction", "Juridiction", 120),
            uri=source.get("url", "urn:sha256:" + digest),
            retrieved_on=now()[:10],
            captured_at=now(),
            media_type=capture["media_type"],
            path=path,
            sha256=digest,
            review_state="candidate",
            admission="admitted",
            access="Examen interne autorisé",
        )
        if capture["media_type"] == "text/html":
            edition["html_encoding"] = "utf-8"
        if meta["category"] == "revised_source":
            if len(meta["targets"]) != 1:
                raise ValueError("Préciser une seule édition remplacée.")
            old = s.get(meta["targets"][0])
            edition.update(
                id=old["id"],
                version=old["version"] + 1,
                supersedes=record_key(old),
                change_reason=data["reason"],
            )
        validate_record(edition)
        db.execute("INSERT OR IGNORE INTO rf_originals VALUES(?,?)", (path, content))
        self.store.cache_original(path, content)
        s._append(edition)
        return record_key(edition)
