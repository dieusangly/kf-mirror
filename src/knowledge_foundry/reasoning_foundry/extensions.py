"""Offline contract boundary for manual work. The caller supplies trusted session and base state."""
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone

from knowledge_foundry.shared.hashing import stable_hash

from .contracts import (check_pins, closure, dependencies, pin_records, record_key,
                        validate_record, validate_records)
from .sources import original_bytes, resolve_passage

DISCOVER = "discover_update_knowledge"
SCENARIOS = "generate_revise_scenarios"
TRAJECTORIES = "generate_revise_trajectories"
VERIFY = "verify_revalidate"
REVIEW = "review_release_export"
ORDER = [DISCOVER, SCENARIOS, TRAJECTORIES, VERIFY, REVIEW]
OUTPUTS = {
    DISCOVER: {"source", "passage", "typology", "vocabulary", "knowledge", "model", "opportunity"},
    SCENARIOS: {"scenario", "reference"}, TRAJECTORIES: {"trajectory"},
    VERIFY: {"capability", "judgment"}, REVIEW: {"review"},
}
REQUIRED = {
    "new_source": [DISCOVER], "revised_source": [DISCOVER, VERIFY],
    "family": [DISCOVER], "topic": [DISCOVER], "category": [DISCOVER],
    "problem": [SCENARIOS], "case": [SCENARIOS], "knowledge_correction": [DISCOVER, VERIFY],
    "scenario_correction": [SCENARIOS, VERIFY], "trajectory_correction": [VERIFY],
    "positive_review": [REVIEW], "negative_review": [REVIEW], "no_action": [],
}
RESTRICTED_ROUTES = {"trajectory_correction": {TRAJECTORIES, VERIFY, REVIEW},
                     "positive_review": {VERIFY, REVIEW}, "no_action": set()}
RIGHTS = {"basis": "Internal contract receipt", "status": "restricted", "allowed_uses": ["engineering", "review"]}


def _time():
    return datetime.now(timezone.utc).isoformat()


def envelope(kind, identity, origin_actor, rights, **fields):
    return {"schema_version": "rf-2", "kind": kind, "id": identity, "version": 1,
            "origin": {"kind": "tool", "actor": origin_actor}, "rights": deepcopy(rights), **fields}


def _revision(row, reason, **updates):
    return {**row, **updates, "version": row["version"] + 1, "supersedes": record_key(row),
            "change_reason": reason}


def _overlaps(left, right):
    # Missing metadata is uncertainty. Only explicit disjoint jurisdictions or dates exclude.
    if left["jurisdiction"] != right.get("jurisdiction", left["jurisdiction"]):
        if "*" not in {left["jurisdiction"], right.get("jurisdiction")}:
            return False
    return (left.get("effective_from", "") <= right.get("effective_until", "9999-12-31")
            and right.get("effective_from", "") <= left.get("effective_until", "9999-12-31"))


def dependency_impact(index, base, targets, changes, scope, broad):
    active = set(base["records"])
    reverse = defaultdict(set)
    for key in active:
        for upstream, _ in dependencies(index[key]):
            reverse[upstream].add(key)
    roots = active.intersection(targets) | {row["supersedes"] for row in changes if "supersedes" in row}
    direct = active.intersection(roots | {child for key in roots for child in reverse[key]})
    transitive = closure(direct, reverse) - direct
    remaining = active - direct - transitive
    possible = {key for key in remaining if broad and _overlaps(scope, index[key].get("impact_scope", {}))}
    return {k: sorted(v) for k, v in dict(direct=direct, transitive=transitive, possible=possible,
                                            unchanged=remaining - possible).items()}


class ContractSession:
    """Single-writer, disposable trusted state. No scheduler, persistence or provider callbacks."""

    def __init__(self, records, base, grants, *, originals, clock=_time):
        self._rows = validate_records(deepcopy(records))
        self._base = base
        validate_record(self._rows[base], "release")
        self._grants = deepcopy(grants)
        self._originals = originals
        self._clock = clock
        self._mode = "demonstration"
        self._history = []
        self._promotions = {}
        self._states = {}
        self._received = {}
        self._review_decisions = set(self._rows[base]["reviews"])
        self._epoch = 0
        self._checked = {}

    @property
    def history(self):
        return [self.get(key) for key in self._history]

    @property
    def mode(self):
        return self._mode

    def get(self, key):
        return deepcopy(self._rows[key])

    def _actor(self, user, role=None):
        # 'user' comes from Accounts.session_user, never a submitted JSON body.
        if not user or type(user.get("id")) is not int:
            raise PermissionError("authenticated account required")
        actor = str(user["id"])
        if role == "admin" and not user.get("admin"):
            raise PermissionError("administrator required")
        if role not in {None, "admin"} and role not in self._grants.get(actor, ()):
            raise PermissionError(f"missing {role} grant")
        return actor

    def _production(self):
        if self._mode != "production":
            raise PermissionError("Production mode required")

    def _append(self, *rows):
        keys = [record_key(row) for row in rows]
        if any(key in self._rows for key in keys):
            raise ValueError("immutable version already exists")
        index = validate_records([*self._rows.values(), *rows])
        self._rows.update((key, deepcopy(index[key])) for key in keys)

    def _event(self, row, actor, transition, status, linked=()):
        mode = row.get("original_mode", row.get("active", self._mode))
        return envelope("event", f"history.{len(self._history) + 1}", actor, RIGHTS,
                        actor=actor, timestamp=self._clock(), subject=record_key(row),
                        original_mode=mode, transition=transition, status=status, linked=list(linked))

    def _record(self, row, actor, transition, status, linked=()):
        event = self._event(row, actor, transition, status, linked)
        self._append(row, event)
        self._history.append(record_key(event))
        return record_key(row)

    def configure(self, user, mode):
        actor = self._actor(user, "admin")
        if mode == self._mode:
            return
        row = envelope("mode", f"mode.{self._epoch + 1}", actor, RIGHTS, active=mode,
                       actor=actor, scope="workspace", timestamp=self._clock())
        self._record(row, actor, "configure", mode)
        self._epoch += 1
        self._mode = mode

    def _latest(self, key, kind):
        row = self._rows[key]
        validate_record(row, kind)
        if f"{row['id']}@{row['version'] + 1}" in self._rows:
            raise ValueError("superseded version")
        return row

    def submit(self, user, identity, payload):
        actor = self._actor(user)
        fields = {"category", "requested_change", "targets", "inputs", "rationale", "typology", "sensitivity", "rights"}
        if set(payload) != fields:
            raise ValueError("unexpected submission fields")
        status = "recorded" if self.mode == "demonstration" else "submitted"
        row = envelope("contribution", identity, actor, **deepcopy(payload), submitter=actor,
                       submitted_at=self._clock(), original_mode=self.mode, admission=status,
                       eligible=False, promotion_of=[])
        if not (row["inputs"] or row["targets"]):
            raise ValueError("scoped input or target required")
        validate_record(row, "contribution")
        for pin in row["inputs"]:
            item = self._rows.get(pin)
            if item and item["kind"] == "source":
                original_bytes(self._originals, item)
        return self._record(row, actor, "submit", status)

    def promote(self, user, key, identity):
        self._production()
        actor = self._actor(user, "admission")
        row = self._latest(key, "contribution")
        if row["original_mode"] != "demonstration" or row["admission"] != "recorded":
            raise ValueError("promotion requires a recorded Demonstration contribution")
        if key in self._promotions:
            raise ValueError("already promoted")
        self._clearance(row)
        proposal = {**row, "id": identity, "version": 1, "original_mode": self.mode,
                    "submitted_at": self._clock(), "admission": "submitted", "promotion_of": [key]}
        self._promotions[key] = self._record(proposal, actor, "promote", "submitted", [key])
        return self._promotions[key]

    def _clearance(self, row):
        for item in [row, *(self._rows[k] for k in row["inputs"] + row["targets"])]:
            if ("engineering" not in item["rights"]["allowed_uses"] or item["rights"]["status"] == "unresolved"
                    or item.get("sensitivity") == "restricted"):
                raise PermissionError("engineering rights or privacy clearance missing")
            if item["kind"] == "source":
                original_bytes(self._originals, item)

    def qualify(self, user, key, decision, reason):
        actor = self._actor(user, None if decision == "withdrawn" else "admission")
        row = self._latest(key, "contribution")
        if decision == "withdrawn":
            if row["submitter"] != actor and not user.get("admin"):
                raise PermissionError("owner or administrator required")
        else:
            self._production()
            if row["original_mode"] != self.mode or row["admission"] not in {"submitted", "needs_clarification"}:
                raise ValueError("ineligible qualification")
        if decision not in {"admitted", "rejected", "needs_clarification", "withdrawn", "no_action"}:
            raise ValueError("invalid admission decision")
        if row["admission"] in {"rejected", "withdrawn", "no_action"}:
            raise ValueError("closed contribution")
        if decision == "admitted":
            self._clearance(row)
        updated = _revision(row, reason, admission=decision, eligible=decision == "admitted")
        return self._record(updated, actor, "qualify", decision)

    def authorize(self, user, identity, *, contributions, inputs, outputs, operations, scope,
                  rationale, exclusions, gaps, budget, access, required_review, path="incremental"):
        self._production()
        actor = self._actor(user, "authorize")
        base = self._rows[self._base]
        admitted = [self._latest(k, "contribution") for k in contributions]
        required = set()
        targets = set()
        allowed = set(base["records"])
        for row in admitted:
            self._clearance(row)
            if not row["eligible"] or row["original_mode"] != "production":
                raise ValueError("contribution is not admitted for processing")
            required.update(REQUIRED[row["category"]])
            allowed.update(row["inputs"])
            targets.update(row["targets"])
            if set(operations) - RESTRICTED_ROUTES.get(row["category"], set(ORDER)):
                raise ValueError("operation outside contribution route")
        if not required <= set(operations) or list(operations) != [op for op in ORDER if op in operations]:
            raise ValueError("missing or unordered routed operations")
        if path == "initial" and (not inputs or not operations):
            raise ValueError("initial request needs approved originals and operations")
        if path == "initial" and (admitted or base["records"]):
            raise ValueError("initial path requires a trusted empty base")
        if path == "initial":
            allowed.update(k for k in inputs if self._rows[k]["kind"] == "source" and self._rows[k]["admission"] == "admitted")
        if not set(inputs) <= allowed or not targets <= set(base["records"]):
            raise ValueError("unadmitted input or stale target")
        if not {k for row in admitted for k in row["inputs"] + row["targets"]} <= set(inputs):
            raise ValueError("request omits a contribution input or target")
        if any(self._rows[k]["kind"] == "passage" and self._rows[k]["source"] not in inputs for k in inputs):
            raise ValueError("passage requires its original in the input allowlist")
        if any(self._rows[k]["kind"] == "source" and self._rows[k]["admission"] in {"rejected", "withdrawn"} for k in inputs):
            raise ValueError("request includes a rejected or withdrawn source")
        if any("engineering" not in self._rows[k]["rights"]["allowed_uses"]
               or self._rows[k]["rights"]["status"] == "unresolved" for k in inputs):
            raise PermissionError("input outside permitted use")
        if not set(outputs.values()) <= {kind for op in operations for kind in OUTPUTS[op]}:
            raise ValueError("output kind outside operation scope")
        if any(isinstance(item, str) and item != "review" for item in required_review):
            raise ValueError("named review requires an exact target, purpose and reviewer role")
        request = envelope("request", identity, actor, RIGHTS, path=path, contributions=list(contributions),
                           base=self._base, base_sha256=stable_hash(base), inputs=pin_records(self._rows[k] for k in inputs),
                           targets=sorted({self._rows[k]["id"] for k in targets}), operations=list(operations), scope=scope,
                           rationale=rationale, exclusions=exclusions, gaps=gaps, budget=budget, access=access,
                           required_review=required_review, outputs=sorted(outputs), output_kinds=outputs,
                           mode=self.mode, authorized_by=actor, state="authorized",
                           no_generation=not set(operations) - {REVIEW})
        key = self._record(request, actor, "authorize", "authorized")
        self._states[key] = "authorized"
        self._checked[key] = self._epoch
        return key

    def _current(self, key):
        self._production()
        row = self._rows[key]
        if key not in self._states or row["base"] != self._base:
            raise ValueError("unknown authorization or stale base")
        for pin in row["contributions"]:
            admitted = self._latest(pin, "contribution")
            self._clearance(admitted)
        check_pins(row["inputs"], self._rows)
        for pin in row["inputs"]:
            item = self._rows[pin]
            if item["kind"] == "source":
                original_bytes(self._originals, item)
        return row

    def recheck(self, user, key):
        actor = self._actor(user, "authorize")
        row = self._current(key)
        if self._states[key] in {"failed", "blocked", "cancelled"}:
            raise ValueError("closed request")
        self._log(row, actor, "recheck", self._states[key])
        self._checked[key] = self._epoch

    def _operational(self, user, key, role):
        actor = self._actor(user, role)
        row = self._current(key)
        if self._checked[key] != self._epoch:
            raise ValueError("explicit authorization recheck required after mode change")
        return actor, row

    def _log(self, row, actor, transition, status):
        event = self._event(row, actor, transition, status)
        self._append(event)
        self._history.append(record_key(event))

    def export_request(self, user, key):
        _, row = self._operational(user, key, "operator")
        if self._states[key] != "authorized":
            raise ValueError("request unavailable for manual execution")
        return deepcopy(row)

    def execution(self, user, key, status):
        actor, row = self._operational(user, key, "operator")
        allowed = {"authorized": {"running", "blocked", "cancelled"}, "running": {"failed", "blocked", "cancelled"}}
        if status not in allowed.get(self._states[key], set()) or (status == "running" and not row["operations"]):
            raise ValueError("invalid manual execution transition")
        self._log(row, actor, "execution", status)
        self._states[key] = status

    def _running_request(self, user, key):
        _, row = self._operational(user, key, "operator")
        if self._states[key] != "running":
            raise ValueError("impact analysis requires a running request")
        return row

    def impact(self, user, key, changes):
        row = self._running_request(user, key)
        contributions = [self._rows[k] for k in row["contributions"]]
        broad = any(c["category"] in {"new_source", "revised_source", "knowledge_correction", "negative_review"}
                    for c in contributions)
        targets = {k for c in contributions for k in c["targets"]}
        return dependency_impact(self._rows, self._rows[self._base], targets, changes, row["scope"], broad)

    def impact_rationale(self, user, key, possible):
        scope = self._running_request(user, key)["scope"]
        if not set(possible) <= self._rows[self._base]["records"].keys():
            raise ValueError("impact target outside current base")
        reasons = {}
        for pin in possible:
            other = self._rows[pin].get("impact_scope", {})
            evidence = []
            if other.get("authority") == scope["authority"]:
                evidence.append("shared authority")
            if set(other.get("topics", ())).intersection(scope["topics"]):
                evidence.append("overlapping topics")
            reasons[pin] = ", ".join(evidence) or "jurisdiction/date overlap with unresolved authority or topic relevance"
        return reasons

    def receive(self, user, result, changes):
        key = result["request"]
        actor, request = self._operational(user, key, "operator")
        validate_record(result, "result")
        if pin_records(changes) != result["changes"] or len(changes) != len(result["changes"]):
            raise ValueError("delta digest or identity mismatch")
        if key in self._received:
            if stable_hash(result) == self._received[key]:
                return "already_received"
            raise ValueError("conflicting result for request")
        if self._states[key] != "running":
            raise ValueError("request is not running")
        if {r["id"]: r["kind"] for r in changes} != request["output_kinds"] or len(changes) != len(request["outputs"]):
            raise ValueError("changes outside authorized outputs")
        run = result["run"]
        if request["no_generation"] and (run["calls"] or run["cost_usd"]):
            raise ValueError("review-only work cannot incur generation calls or cost")
        if run["calls"] > request["budget"]["max_calls"] or run["cost_usd"] > request["budget"]["max_cost_usd"]:
            raise ValueError("run exceeds authorized budget")
        if result["required_review"] != request["required_review"]:
            raise ValueError("result differs from authorized review requirements")
        impact = self.impact(user, key, changes)
        if result["impact"] != impact or result["impact_rationale"] != self.impact_rationale(user, key, impact["possible"]):
            raise ValueError("impact report differs from base dependencies")
        allowed = set(request["inputs"]) | set(result["changes"])
        base = self._rows[self._base]
        for row in changes:
            if row.get("impact_scope") != request["scope"]:
                raise ValueError("candidate outside authorized scope")
            if "engineering" not in row["rights"]["allowed_uses"]:
                raise ValueError("candidate outside authorized rights")
            if not {k for k, _ in dependencies(row)} <= allowed:
                raise ValueError("delta reads outside input allowlist")
            if "supersedes" in row and row["supersedes"] not in base["records"]:
                raise ValueError("revision does not supersede active base version")
            if (row.get("review_state") == "accepted" or row.get("decision", "pending") != "pending"
                    or row.get("admission", "proposed") != "proposed"
                    or row.get("independent_review", "pending") != "pending"):
                raise ValueError("candidate cannot issue an admission or review decision")
            if row["kind"] == "review" and row.get("supersedes") in self._review_decisions:
                raise ValueError("candidate cannot supersede an authenticated review decision")
        # Resolve against the actual original again, including unchanged passages used by the request.
        index = {**self._rows, **{record_key(r): r for r in changes}}
        for pin in allowed:
            item = index[pin]
            if item["kind"] == "source":
                original_bytes(self._originals, item)
            if item["kind"] == "passage":
                resolve_passage(self._originals, index[item["source"]], item)
        event = self._event(result, actor, "receive", "pending_review", [key])
        self._append(*changes, result, event)
        self._history.append(record_key(event))
        self._received[key] = stable_hash(result)
        self._states[key] = "result_received"
        return "pending_review"

    def review(self, user, identity, *, target, decision, reason, role="expert", purpose="review", previous=None):
        self._production()
        actor = self._actor(user, role)
        if role not in {"expert", "independent_reviewer", "owner"}:
            raise PermissionError("version-bound reviewer grant required")
        if role == "independent_reviewer" and any(
            event["actor"] == actor and event["transition"] == "receive"
            and target in self._rows[event["subject"]]["changes"] for event in self.history
        ):
            raise ValueError("independent reviewer staged this target")
        row = envelope("review", identity, actor, RIGHTS, target=target, actor=actor, role=role, purpose=purpose,
                       mode=self.mode, timestamp=self._clock(), decision=decision, reason=reason)
        if previous:
            old = self._latest(previous, "review")
            if (previous not in self._review_decisions or old["id"] != identity or old["target"] != target
                    or old["actor"] != actor or old["role"] != role or old.get("purpose", "review") != purpose):
                raise ValueError("review correction requires the original authority, target and purpose")
            row = _revision(old, reason, decision=decision, timestamp=self._clock())
        key = self._record(row, actor, "review", decision)
        self._review_decisions.add(key)
        return key

    def validate_release(self, user, key, release):
        """Check a proposed new manifest against trusted state. This does not publish it."""
        actor, request = self._operational(user, key, "release")
        if self._states[key] != "result_received":
            raise ValueError("release requires a received candidate")
        validate_record(release, "release")
        if release["base"] != self._base or release["authorized_by"] != actor:
            raise ValueError("release authority or base mismatch")
        result = next(r for r in self._rows.values() if r["kind"] == "result" and stable_hash(r) == self._received[key])
        if release["inputs"].get(record_key(result)) != stable_hash(result):
            raise ValueError("missing candidate provenance")
        validate_records([*self._rows.values(), release])
        base_keys = set(self._rows[self._base]["records"])
        changes = set(result["changes"])
        selected = set(release["records"])
        required_originals = {
            dep for key in selected & (base_keys | changes) for dep, _ in dependencies(self._rows[key])
            if dep in request["inputs"] and dep != self._rows[key].get("supersedes")
            and self._rows[dep]["kind"] == "source" and self._rows[dep]["admission"] == "admitted"
        }
        if not selected <= base_keys | changes | required_originals or not set(result["impact"]["unchanged"]) <= selected:
            raise ValueError("release changes unrelated content")
        replaced = {self._rows[k].get("supersedes") for k in selected & changes}
        # An admitted input edition can replace the predecessor targeted by the same source revision.
        for pin in request["contributions"]:
            contribution = self._rows[pin]
            if contribution["category"] == "revised_source":
                editions = selected.intersection(required_originals, contribution["inputs"])
                predecessors = {self._rows[k].get("supersedes") for k in editions}
                replaced.update(predecessors.intersection(contribution["targets"]))
        if not (base_keys - selected) <= replaced:
            raise ValueError("unapproved removal of base records")
        if set(release["supersessions"]) != base_keys - selected:
            raise ValueError("release must inventory replaced or withdrawn records")
        self._reviewed_selection(selected, release, result, changes | (required_originals - base_keys))
        return stable_hash(release)

    def _reviewed_selection(self, selected, release, result, changes):
        affected = set().union(*(result["impact"][k] for k in ("direct", "transitive", "possible")))
        if not set(release["reviews"]) <= self._review_decisions:
            raise ValueError("release requires authenticated review decisions")
        reviews = [self._latest(k, "review") for k in release["reviews"]]
        approvals = {(r["target"], r.get("purpose", "review"), r["role"]) for r in reviews
                     if r["mode"] == "production" and r["decision"] == "accepted"
                     and r["role"] in {"expert", "owner", "independent_reviewer"}
                     and r["role"] in self._grants.get(r["actor"], ())}
        for req in self._rows[result["request"]]["required_review"]:
            if isinstance(req, dict) and (req["target"], req["purpose"], req["role"]) not in approvals:
                raise ValueError("missing authorized version-bound review for " + req["target"])
        reviewed = {target for target, _, _ in approvals}
        use = release["use"]
        for key in selected:
            row = self._rows[key]
            if row["kind"] == "source":
                if row["admission"] != "admitted":
                    raise ValueError("release requires an admitted original")
                original_bytes(self._originals, row)
            if row["kind"] == "passage":
                resolve_passage(self._originals, self._rows[row["source"]], row)
            if any(dep not in selected and dep != row.get("supersedes") for dep, _ in dependencies(row)):
                raise ValueError("release lacks current dependencies")
            if row.get("review_state") in {"withdrawn", "disputed", "rejected", "requires_revision"}:
                raise ValueError("withdrawn or disputed content")
            decisions = [self._rows[k] for k in self._review_decisions if self._rows[k]["target"] == key
                         and f"{self._rows[k]['id']}@{self._rows[k]['version'] + 1}" not in self._rows]
            if any(r["decision"] in {"rejected", "revise"} for r in decisions):
                raise ValueError("unresolved adverse decision")
            if (key in affected | changes or use == "training") and key not in reviewed:
                raise ValueError("affected or new content requires version-bound review")
        if use == "training":
            # Production verifier/export qualification and provider-use receipts belong to the release service.
            raise PermissionError("training qualification unavailable in the fixture contract session")

    def refresh_base(self, trusted_base):
        """Consume the current release pointer from trusted storage after a concurrent publication."""
        validate_record(self._rows[trusted_base], "release")
        self._base = trusted_base
        self._review_decisions.update(self._rows[trusted_base]["reviews"])
