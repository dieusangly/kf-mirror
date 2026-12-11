"""Transactional rf-2 sessions in the authenticated Contributors SQLite store."""

from contextlib import closing, contextmanager
from copy import copy
import json
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

from knowledge_foundry.reasoning_foundry.contracts import record_key
from knowledge_foundry.reasoning_foundry.extensions import ContractSession, SCENARIOS, TRAJECTORIES
from knowledge_foundry.reasoning_foundry.sources import original_bytes
from knowledge_foundry.shared.hashing import stable_hash
from .accounts import connect


GRANTS_TABLE = """CREATE TABLE IF NOT EXISTS rf_grants (
    user_id INTEGER REFERENCES users, role TEXT, PRIMARY KEY(user_id, role))"""


def grant_role(path, email, role):
    if role not in {
        "internal",
        "expert",
        "independent_reviewer",
        "admission",
        "authorize",
        "operator",
        "release",
        "owner",
    }:
        raise ValueError("Rôle inconnu.")
    with closing(connect(path)) as db, db:
        uid = db.execute("SELECT id FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
        if not uid:
            raise ValueError("Compte inconnu.")
        db.execute(GRANTS_TABLE)
        db.execute("INSERT OR IGNORE INTO rf_grants VALUES(?,?)", (uid[0], role))


class StoredSession(ContractSession):
    """Immutable rf-2 rows plus small mutable authorization indexes, committed together."""

    def _check_generation_scope(self, operations, inputs):
        if not {SCENARIOS, TRAJECTORIES}.intersection(operations):
            return
        rules = {pin for pin in inputs if self._rows[pin]["kind"] == "knowledge"}
        if not rules:
            return
        active = self._rows[self._base]["records"]
        models = {pin for pin in inputs if self._rows[pin]["kind"] == "model"}
        models.update(self._rows[pin]["model"] for pin in inputs
                      if self._rows[pin]["kind"] in {"scenario", "opportunity"})
        if not models:
            models = {pin for pin in active if self._rows[pin]["kind"] == "model"}
        if len(models) != 1 or not models.issubset(active):
            raise ValueError("Préciser le modèle de la base applicable aux prémisses de génération.")
        model, = models
        excluded = rules.difference(self._rows[model]["generation_scope"])
        if excluded:
            raise ValueError(f"Connaissances hors du périmètre de génération de {model} · "
                             + ", ".join(sorted(excluded)))

    def authorize(self, user, identity, **plan):
        self._check_generation_scope(plan["operations"], plan["inputs"])
        return super().authorize(user, identity, **plan)

    def restore(self, db):
        session = copy(self)
        session._rows = dict(self._rows)
        session._rows.update(
            (key, json.loads(data)) for key, data in db.execute("SELECT pin, body FROM rf_records")
        )
        session._grants = {}
        for uid, role in db.execute("SELECT user_id, role FROM rf_grants"):
            session._grants.setdefault(str(uid), []).append(role)
        for (uid,) in db.execute("SELECT id FROM users WHERE admin=1"):
            session._grants.setdefault(str(uid), []).extend(
                ("internal", "admission", "authorize", "operator", "owner", "release")
            )
        state = json.loads(db.execute("SELECT state FROM rf_workspace").fetchone()[0])
        for name, value in state.items():
            setattr(session, "_" + name, set(value) if name == "review_decisions" else value)
        return session

    def _current(self, key):
        request = super()._current(key)
        self._check_generation_scope(request["operations"], request["inputs"])
        if "authorize" not in self._grants.get(request["authorized_by"], ()):
            raise PermissionError("L’habilitation de l’autorité a changé.")
        for pin in request["contributions"]:
            for original in self._rows[pin]["promotion_of"]:
                self._latest(original, "contribution")
        return request

    def state(self):
        names = ("base", "mode", "epoch", "history", "states", "checked", "received", "promotions")
        return {k: getattr(self, "_" + k) for k in names} | {
            "review_decisions": sorted(self._review_decisions)
        }

    def admit(self, row, original=None):
        if original and record_key(original) not in self._rows:
            self._append(original)
        self._append(row)

    def release(self, user, request, release):
        digest = self.validate_release(user, request, release)
        self._append(release)
        self.refresh_base(record_key(release))
        self._states[request] = "released"
        return digest


class FoundryStore:
    def __init__(self, path, rows, base, originals, *, account_access=False):
        self.path = path
        self.account_access = account_access
        self.scratch = TemporaryDirectory(prefix="contributors-originals-")
        self.originals = Path(self.scratch.name)
        for row in rows:
            if row["kind"] == "source":
                content = original_bytes(originals, row)
                dest = self.originals / row["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
        self.seed = StoredSession([*rows, base], record_key(base), {}, originals=self.originals)
        with closing(connect(path)) as db, db:
            db.execute(GRANTS_TABLE)
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS rf_workspace (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1), seed TEXT NOT NULL, state TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS rf_records (pin TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS rf_receipts (
                    contribution_id INTEGER REFERENCES contributions, version INTEGER, status TEXT NOT NULL,
                    actor INTEGER REFERENCES users, occurred_at TEXT NOT NULL, reason TEXT NOT NULL,
                    PRIMARY KEY(contribution_id,version));
                CREATE TABLE IF NOT EXISTS rf_promotions (original INTEGER PRIMARY KEY REFERENCES contributions,
                    proposal INTEGER UNIQUE REFERENCES contributions);
                CREATE TABLE IF NOT EXISTS rf_request_reviews (
                    request TEXT REFERENCES rf_records, review TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS rf_originals (path TEXT PRIMARY KEY, content BLOB NOT NULL);
                CREATE TABLE IF NOT EXISTS rf_releases (pin TEXT PRIMARY KEY,
                    request TEXT UNIQUE REFERENCES rf_records, actor INTEGER REFERENCES users, occurred_at TEXT NOT NULL);
            """
            )
            db.execute("BEGIN IMMEDIATE")
            digest = stable_hash(base)
            db.execute(
                "INSERT OR IGNORE INTO rf_workspace VALUES(1,?,?)", (digest, json.dumps(self.seed.state()))
            )
            if db.execute("SELECT seed FROM rf_workspace").fetchone()[0] != digest:
                raise ValueError("La base initiale diffère de celle de cette copie SQLite.")
            for name, content in db.execute("SELECT path,content FROM rf_originals"):
                self.cache_original(name, content)

    def cache_original(self, name, content):
        dest = self.originals / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)

    @staticmethod
    def _account_exists(db, user):
        if not user or type(user.get("id")) is not int:
            return False
        return db.execute("SELECT 1 FROM users WHERE id=?", (user["id"],)).fetchone() is not None

    def permitted(self, user):
        if self.account_access:
            with closing(connect(self.path)) as db:
                return self._account_exists(db, user)
        if user["admin"]:
            return True
        with closing(connect(self.path)) as db:
            return bool(
                db.execute(
                    "SELECT 1 FROM rf_grants WHERE user_id=? AND role='internal'", (user["id"],)
                ).fetchone()
            )

    @contextmanager
    def session(self, user, *, write=False):
        with closing(connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            session = self.seed.restore(db)
            if self.account_access and self._account_exists(db, user):
                grants = session._grants.setdefault(str(user["id"]), [])
                if "internal" not in grants:
                    grants.append("internal")
            session._actor(user, "internal")
            # A second server may have admitted an original since this process started.
            for (name,) in db.execute("SELECT path FROM rf_originals"):
                if not (self.originals / name).exists():
                    content = db.execute("SELECT content FROM rf_originals WHERE path=?", (name,)).fetchone()[
                        0
                    ]
                    self.cache_original(name, content)
            previous = set(session._rows)
            yield db, session
            if write:
                db.executemany(
                    "INSERT INTO rf_records VALUES(?,?)",
                    (
                        (k, json.dumps(session._rows[k], ensure_ascii=False))
                        for k in session._rows.keys() - previous
                    ),
                )
                db.execute("UPDATE rf_workspace SET state=?", (json.dumps(session.state()),))

    def close(self):
        self.scratch.cleanup()
