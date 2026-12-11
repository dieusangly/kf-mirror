# Tax Law — training development plan and handoff

**Revision:** 11 December 2026

**Status:** T4 qualification is complete. Training release is withheld with zero eligible rows. T3 remains accepted for internal documentary review only. [T4 gate](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/gate.json)

**Audience:** project owner, Codex sessions, Tax Law experts.

**Companion:** [Reasoning Foundry development plan (B1–B7)](reasoning-foundry-development-plan.md)

## 0. Status and next session

This plan records the scope, acceptance gates and next assignment. Keep detailed evidence in versioned run artifacts and record decisions in [Section 8](#8-execution-evidence-and-decisions).

| Stage | Status | Evidence or next action |
| --- | --- | --- |
| T1 — Scope, sources and shared contracts | Accepted | [Scope and replay](#t1-gate). Internal engineering and review only |
| T2 — Initial and expanded discovery | Accepted | [42 documentary tasks and six expert referrals](#expanded-t2-gate) |
| T3 — Cases, answers and reviewed reasoning | Accepted | [Complete cases and independent decisions](#t3-complete-gate). 18 training-group cases and five development-group cases. |
| T4 — Training-data qualification and export | Completed, release withheld | [Zero eligible rows and outstanding holds](#t4-qualification-gate) |
| T5 — Qwen SFT and evaluation | Not started | Blocked on a qualified dataset. No compute authorized. |

The table shows the active work. Historical run identifiers and decisions stay with their artifacts. Documentary acceptance is not expert approval, training eligibility, permission to spend or publication authorization.

### Active next-session handoff

T4 qualification ran once. Training release was withheld with zero eligible rows. [T4 gate](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/gate.json)

**Owner next action.** Supply the missing rights and expert evidence before reopening T4 with the prompt below. [Eligibility ledger](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/eligibility-ledger.json)

**Model:** GPT-6.2 Sol / High. **Independent release reviewer:** GPT-6.2 Astra / High.

```text
Read the applicable AGENTS.md instructions and doc/tax-law-training-development-plan.md. Reopen T4 only under Section 6, with zero paid usage, after the missing rights and expert evidence is supplied. Use the accepted edition at artifacts/reasoning-foundry/tax-law/20261210-t3-cases-001/ and the held audit at artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/. Verify their gate pins, reassess only the affected exact versions and downstream dependencies, and preserve the frozen splits.

Write a new T4 ledger, exact-version manifest, coverage and gate result. Check the Production collator and refusal replacement without training. Export only after independent release clearance and an authorized Production decision. Otherwise keep the refusal and withhold the export. Stop at T4. Do not start T5, train, provision compute, deploy or publish.
```

### Consumed T3 owner assignment

```text
Read the applicable AGENTS.md instructions and doc/tax-law-training-development-plan.md. Execute T3 only, as specified in Section 6. Use the accepted `expansion` review release in `artifacts/archive/reasoning-foundry/20261207-t3-001/` and the pinned mod-fiscal-documentaire@3 model.

Cover all 23 nonsealed cases: 18 in training groups and five in development groups. Reuse the existing facts, questions and reviewed answers. Add a visible reasoning explanation with exact fact and source references and dependencies on earlier steps. Do not invent support or change the substance of an answer when adding its steps. If a correction is necessary, record a new version and have it reviewed. Keep the nine sealed cases and their answers outside this work and out of Foundry.

Have an independent reviewer first solve each case from its facts, question and permitted sources, without seeing the expected answer or steps. Then freeze those findings and review the complete case, answer and reasoning together. Record version-specific decisions and any expert holds.

Publish the accepted complete cases in a new artifacts/reasoning-foundry/tax-law/YYYYMMDD-t3-cases-001/ edition for authorized review. Include case-catalog.json, lineage, source pins, exact case/answer/explanation hashes, decisions and a coverage ledger. Preserve the existing case and answer versions when their content is unchanged. Check visibility in Foundry, links to passages and previous steps, and the exact target of a deposited opinion. Publish no case as complete if its required review is pending.

Use the archived T3 release only as an input and provenance record. Package the full nonsealed cases, answers, reasoning steps, review decisions and lineage in the new release. Preserve the versions and hashes of unchanged records. Source editions may resolve from the accepted T2 release, but no required file may resolve from the archived T3 release.

Before accepting the new release, verify it in a test environment where the archive is unavailable. Foundry must load the new release and display the authorized cases, answers, step dependencies and cited passages. T4 must be able to inspect the new release without the archive. Keep the nine sealed cases and answers out of the consultation release and worker inputs.

Stop at the T3 gate. Do not start T4, export training data, train, deploy, acquire new editions or incur paid usage. Preserve previous manifests and receipts.
```

## 1. Mission and scope

Use Reasoning Foundry to present source-backed tax cases and answers for expert contribution. Prepare qualified examples for supervised fine-tuning (SFT) of a post-trained Qwen model. Evaluate what the model learns without relying on a hosted service or on review materials at inference.

- Domain: **Droit fiscal**, alongside KYC, BE and the existing Articulation du KYC et du BE. French jurisdiction and French-language cases first. Proposed initial scope: five complementary French corporate-tax topics (Section 3.1). Validate their source completeness, verification feasibility and expert availability at T1. Use the admitted topics within their reviewed documentary scope.
- Build a reusable workflow for future Tax Law topics and cross-domain cases. Target meaningful coverage across the initial topics; add further topics and cross-domain cases incrementally. Do not attempt all French Tax Law in one batch. Droit fiscal and its generated cases must be accessible in the existing Contributors UI.
- Produce qualified knowledge QA, rule applications, source-linked explanations, verification/correction examples and an independent benchmark. Prepare preference and executable-reward data only where supported; DPO, RL/GRPO and OPD are follow-on work, not mandatory for the first proof of concept.
- The objective is to train and ultimately deploy an open-weight French tax reasoning model locally, where inference must run without a hosted model service. Qwen3.5-9B is the intended student. Codex coordinates the work. Local deployment is a later release decision.
- No foundational retraining, CPT, new generic ontology platform, mandatory graph database, autonomous job service or public deployment. No modification of accepted historical AML/CFT artifacts or expansion of their permitted uses by implication.

## 2. Architecture and reuse

```text
Authoritative native sources + typology + admitted expert contributions
                              |
                 Agent-driven Foundry (Codex)
                  /                         \
   KF: domain knowledge model       RF: tasks, cases,
   vocabulary, rules, evidence      answers, reasoning steps, judgments
                  \                         /
                Reviewed versioned rf-2 assets
                              |
     Training-data qualification, splitting and export
                              |
          Qwen student post-training (Unsloth on RunPod; SFT first)
                              |
          Independent evaluation without tools
```

KF and RF are complementary logical capabilities, not mandatory separate execution pipelines. Use the proven raw-source-first workflow of B2–B5. Codex may iterate between knowledge modelling and case design, but pin and review the model admitted for a batch before producing dependent references. Revisions must trigger dependency-aware reassessment. Keep structured knowledge distinct from case facts, candidate answers and judgments, even when generated by the same agent.

| Existing asset | Reuse / minimal extension |
| --- | --- |
| `schemas/reasoning-foundry-v2.json`, `reasoning_foundry/contracts.py` | Source, vocabulary, knowledge, model, typology, case, reference, trajectory, judgment, review and release contracts; extend compatibly where needed |
| `reasoning_foundry/sources.py` | Preserve originals and exact passage locators; add native XML/other adapters only when needed |
| `trajectories.py`, `trace_checks.py`, `verification.py` | Isolated solver inputs, reusable step and evidence checks, and versioned verifier backends |
| `reasoning_engine/runtime.py` | Optional checked symbolic execution under supported semantics; not a mandatory legal reasoning engine |
| Contributors and `extensions.py` | Reuse admission, scoped work requests, manual agent execution, reviews, corrections, versioning and controlled releases; expose Tax Law domains, cases, difficulty and eligibility in the existing UI |
| `knowledge_engineering/`, `retrieval/` | Optional for difficult documents and indexing; not prerequisite to Tax Law modelling |
| New training-data layer | Model-independent builders, qualification, split validation, manifests and export adapters. Choose smallest fitting package after inspecting repo. Keep Qwen trainer/configuration separate from core RF. |

Do not duplicate a working service or require an exhaustive ontology. Prefer native XML/HTML/JSON from publishers; preserve immutable originals and reproducible locators. Structured digital documents are not themselves a legal knowledge model.

## 3. Tax Law typology, sources and difficulty

### 3.1 Typology

Use the four dimensions `domain`, `topic`, `category` and `problem` in the Foundry catalog vocabulary. The rf-2 reader maps the stored `family` dimension to `domain`; it does not rewrite the original records.

| Dimension | Example |
| --- | --- |
| Domain | Droit fiscal |
| Topic (Sujet) | Régime mère-fille; déductibilité des charges; déficits fiscaux; TVA — droit à déduction; procédures fiscales |
| Category (reasoning operation) | Qualifier, documenter, calculer, dater, rapprocher; add exception/verification categories only if not covered |
| Problem | Determine eligibility; handle exclusions; select applicable edition; calculate consequence; identify missing facts |

Proposed initial coverage (professional topics, not a claim of exhaustive legal coverage):

| Topic | Candidate tasks and reasoning operations |
| --- | --- |
| Régime mère-fille | Eligibility, participation, holding periods, exclusions and fiscal consequences |
| Déductibilité des charges | Qualify expenses, distinguish deductible/non-deductible amounts, evidence, exceptions |
| Déficits fiscaux | Determine eligible losses, apply carry-forward/carry-back rules, limits and dates within scope |
| TVA — droit à déduction | Eligibility, exclusions, mixed activities, deductions and calculations |
| Procédures fiscales | Deadlines, procedural prerequisites, evidence and consequences of missing information |

For each topic, discover distinct professional tasks from the actual admitted sources and expert needs; map reasoning operations, difficulty, rules and exceptions. T1 may propose a replacement topic or a narrower scope for owner approval if source completeness or review capacity are insufficient. Expansion candidates: fiscalité internationale, fiscalité des groupes and fiscalité patrimoniale; admit cross-domain tasks only when both legal domains are adequately sourced and reviewed. Do not hard-code an exhaustive topic list. Allow multiple domain references where reasoning genuinely crosses domains. Retain `ty-liaison` and historical IDs; do not migrate past cases merely to eliminate the existing mixed domain. New Tax Law + KYC/BE cases may cover tax residence evidence, shareholding or cross-border structures. Distinguish AML beneficial ownership from tax-treaty beneficial ownership and each applicable legal regime. Shared vocabulary requires explicit semantic equivalence, not label similarity.

### 3.2 Difficulty

Keep existing free-text `complexity`; add case metadata `difficulty_level` with enum `facile`, `moyen`, `difficile` (display label Niveau: Facile/Moyen/Difficile). Required for newly generated Tax Law cases; legacy records remain valid without it and display Non renseigné. If strict rf-2 validation cannot be extended compatibly, use a versioned compatible contract or explicit migration; do not rewrite old hashes. Validate export/UI support where applicable.

| Difficulty | Assignment rubric |
| --- | --- |
| Facile | Direct application, few conditions, clear evidence |
| Moyen | Linked conditions/rules, an exception, temporal issue or nontrivial calculation |
| Difficile | Interacting regimes, multi-hop dependencies, competing interpretations or substantial evidence/temporal complexity |

Assign a difficulty level to each case. Record the rationale in `complexity`, review the level without using student success as the definition, and report actual difficulty empirically during evaluation. No forced balance at the cost of legal realism. Keep difficulty and internal answer-bearing metadata outside blind solver inputs unless expressly part of the task.

### 3.3 Source inventory

| Source | Intended use |
| --- | --- |
| [Légifrance](https://www.legifrance.gouv.fr/) | CGI, LPF, laws, regulations, versioned articles and cross-references |
| [BOFiP-Impôts](https://bofip.impots.gouv.fr/) | Administrative doctrine and examples, distinct from statutory authority |
| [Conseil d'État](https://www.conseil-etat.fr/) / administrative justice open data | Relevant jurisprudence and interpretive scope |
| [EUR-Lex](https://eur-lex.europa.eu/) | EU law and judgments when necessary |
| Admitted expert contributions | Realistic cases, interpretation and corrections; anonymize or synthesize facts |

At acquisition, verify exact editions, authority, publication/effective dates, applicability, original URI, bytes/hash, locator semantics, permitted access and reuse (engineering, training, distribution separately). Resolve relevant cross-references and transitional provisions. Do not assert current consolidated law from an incomplete snapshot. Record explicit gaps and exclude unsupported applications. Verify source and provider terms before training use; public accessibility is not sufficient.

### 3.4 Reasoning Foundry review workflow

Explorer lists the 23 tax cases from the pinned T3 edition. Foundry uses a dedicated SQLite store for accounts and opinions. All signed-in users of the local consultation UI can open the retained answer and its documented steps, with links to facts, earlier steps and exact source passages. **Justification de la réponse** contains the author's supporting findings, missing information and alternatives. **Provenance et relecture** identifies the decision on the case, answer and explanation. The nine sealed tax cases and their answers stay in the offline benchmark. [Foundry guide](../apps/reasoning_foundry/README.md) · [T3 release and lineage](../artifacts/reasoning-foundry/tax-law/20261210-t3-cases-001/lineage.json)

The app groups variants with their base case and finds them through search even when the group is folded. New case catalogs use `foundry-cases-1` and preserve the original version and digest for feedback and audit. The T3 manifest pins `case-catalog.json` for the nonsealed consultation release. Keep evaluation lineage private and retain the frozen splits. [Catalog format and replay](../apps/reasoning_foundry/README.md#domaines-cas-de-base-et-variantes)

Any signed-in user of the local consultation UI can submit an opinion on the answer version or return to the sheet without submitting. The receipt records the target version, lot and digest. **Suivre les demandes** shows its current status and **Historique** records dated events. A deposit starts no processing. Dataset qualification separately checks the documentary decision, expert review, training rights, split and authorization for each retained version. [Reasoning Foundry guide](../apps/reasoning_foundry/README.md)

### 3.5 T1 scope and source discovery

The reference date is **31 December 2024**, for a domestic company in metropolitan France, working in French. Use the date of the relevant distribution, expense, tax period or procedural act when testing applicability. The first slice is a domestic, non-group distribution to a company subject to IS. T2 first checks the title and holding evidence and the applicable edition. The full five-topic coverage remains a discovery objective.

| Topic | Editions captured for the reference date | First question and limits |
| --- | --- | --- |
| Régime mère-fille | CGI 145 and 216, DGFiP BOI-IS-BASE-10-10-10-10 of 26 June 2024 | Which facts about the parties and titles are missing? Check exclusions, cross-references and transitions before admitting a rule. Groups, restructurings and cross-border distributions are outside the slice. |
| Déductibilité des charges | CGI 39 and 209 | Examine work performed, amount and supporting evidence for personnel expenses. Expert assessment of reasonableness is outstanding. Interest limits, provisions and depreciation are outside the slice. |
| Déficits fiscaux | CGI 209 and 220 quinquies | Distinguish direction of report, available profit and election dates. Prior elections, special regimes and reorganizations need additional evidence. |
| TVA — droit à déduction | CGI 271 | Tie a domestic purchase to use, invoice and tax period. Before calculating a deduction, resolve CGI 269/289, annexe II 205–207 and applicable EU provisions. Mixed-use coefficients remain excluded. |
| Procédures fiscales | LPF L57 and L11 | Identify the act, receipt and extension request. Check R*57-1, service, non-working days and applicable case law before deciding timeliness or procedural consequences. |

**Source evidence.** DILA's 8 November 2026 LEGI stock yielded eight original XML articles. The member index records the edition IDs and half-open validity intervals. The rf-2 records convert finite ends to inclusive last days and omit the open-ended sentinel. Publication dates for the legislation and transition-specific effects require checking against the amending acts. The ninth original is administrative doctrine with an explicit publication date. One exact passage per edition supports locator testing. Article coverage alone cannot establish that an application is correct. Conseil d’État, EUR-Lex and expert contributions are discovery leads with zero retained items. [Archive members](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/members.json) · [rf-2 records](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/sources-passages.json) · [Passage replay](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/passages.log)

Preserve DILA or DGFiP attribution with each original, edition and publication or update date. The independent reviewer reads the allowlisted originals before seeing the author’s model. Refer ambiguous legal interpretations to a qualified French tax expert through Contributors.

**Catalog and intake.** The 14 rf-2 candidates comprise one domain, five topics, five problem descriptions and three tax-specific operations. The B2 definitions of Calculer, Dater and Rapprocher refer to ownership or vigilance. T1 gives their fiscal counterparts distinct IDs. Qualifier and Documenter are possible semantic matches for T2 review. The domain is selectable in Explorer before there are fiscal cases. Candidate entries are read-only and outside the release. The existing submission form accepts targetless typology proposals. Qualification, version-bound work requests, manual intake, review and an authorized release make actual records eligible for association. No proposal grants access to a protected result. [Versioned seed](../config/reasoning-foundry-typology-candidates.json) · [Browser check](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/browser.json)

For T2, use the authorized original-byte bundle offline. The uploader accepts native XML via the existing source qualification path. For a publisher HTML page with active elements, use the dated URL for proposal and obtain a permitted static publisher edition for Contributors admission. Bind that edition and recompute its passage pins. T3 must test real released cases, including cross-domain metadata, difficulty and access to source-linked steps on the corresponding reviewed answer versions. T4 must check eligibility and release decisions. Keep benchmark assets outside catalog and worker allowlists. Dataset and release actors retain the existing Demonstration/Production separation.

**Original budget for the T2 baseline.** One discovery session, one independent source-review pass and at most two hours of owner-supplied French tax expertise if available. Allow up to four additional dated official editions, 20 additional passage pins, 12 candidate knowledge items and two tasks per topic, ten total. These are ceilings. Prepare per-topic operations, levels, independent-group coverage and proposed case/benchmark counts for T3. Narrow or withhold any unreviewable scope. Incremental monetary budget is zero, including paid model calls and cloud compute. Section 6 sets the proposed budget for expanded discovery.

## 4. Dataset design

Use these terms in the plan, Contributors labels, implementation documentation and new reports. The French Contributors interface displays **Tâche**. The rf-2 field names below identify the corresponding stored data. [rf-2 schema](../schemas/reasoning-foundry-v2.json)

| Term | Meaning |
| --- | --- |
| Topic | Subject area, such as régime mère-fille. A typology entry with dimension `topic` identifies it. |
| Task | A reusable instruction supported by versioned knowledge. The rf-2 record kind is `opportunity`. Its `question` field describes what to do. The typology dimension `problem` classifies it. Count distinct tasks by task, excluding paraphrases and superseded versions. |
| Case | Concrete facts and a question. The catalog calls it a `case`; accepted rf-2 records retain `kind: "scenario"` and their existing input fields. |
| Base case and variant | A base case has related cases. Each variant links to the exact base-case version via `variant_of` and stays in the same `group`. |
| Model input | The material the model receives for a task, including any supplied facts and permitted source excerpts. |
| Training example | One model input paired with one approved target answer for supervised fine-tuning. Unsloth receives qualified training examples. |

All dataset rows must derive from versioned, qualified assets, with a manifest mapping row IDs to source editions, knowledge, answer and reasoning versions, review decisions, generation method/model and split group. Keep provenance metadata separate from model-facing text; record dates in legal model inputs where relevant. Include both knowledge acquisition and reasoning tasks because the planned post-training does not include continued pre-training (CPT).

| ID | Dataset | Origin and target | Use |
| --- | --- | --- | --- |
| D1 | Knowledge QA | Qualified definitions, rules, relationships, exceptions, applicable editions | SFT; closed-book and contextual variants |
| D2 | Rule applications | Facts + individual rules; positive, negative, boundary and unknown outcomes | SFT |
| D3 | Professional reasoning | Case, reviewed answer and independently checked source-linked steps | SFT |
| D4 | Verification/correction | Real or controlled erroneous answers, localized error, supported correction | SFT; process labels where qualified |
| D5 | Preference pairs | Same model input, accepted and demonstrably inferior answer with rationale | Optional DPO later |
| D6 | Verifiable tasks | Model input, independent executable checker and reference under declared semantics | Optional RLVR/GRPO later |
| BENCH | Independent evaluation | Held-out knowledge, application, compositional, counterfactual and correction tasks | Evaluation only, never training |

Produce model-independent canonical records first, then conversational SFT and optional preference/reward formats. Do not export unsupported reasoning as positive targets; distinguish unsupported verification from incorrect reasoning. Natural-language legal judgments require qualified expert review; exact quotation or arithmetic correctness does not certify legal applicability. No hidden chain-of-thought extraction: generate explicit professional solution explanations and observable checkpoints.

One task can yield several cases with different facts. A case can supply multiple training examples for its fixed task, such as a closed-book model input and a model input with the source excerpt. If the task changes from identifying a date to correcting a proposed date, create a second, linked case. Assign related cases and their training examples to the same split group. Knowledge training examples can also come directly from reviewed sources.

**Scale and coverage.** The current T3 release supports engineering and expert review. The following are planning targets for training and expansion, not evidence of qualification or statistical power.

| Measure | First training evaluation (T5) | Later expansion |
| --- | ---: | ---: |
| Admitted topics | 5 | 8–10 |
| Distinct admitted tasks | 40–60 | 100–200 |
| Training cases including variants | 150–300 | 500–1,000 |
| Qualified training examples | 1,000–3,000 | 5,000–10,000 |
| Independent evaluation cases | 150–250 | 300–500 |

T3 freezes the groups before case variants are derived. Count distinct rules, tasks, groups, cases, qualified examples and processed tokens. Report coverage by topic, difficulty and reasoning operation. Keep related cases and their derivatives in the same split. Measure the knowledge, reasoning and general-retention mixture. Do not count unreviewed content or reserved groups toward data targets. The current benchmark is too small for strong topic-level conclusions. [T3 coverage and limitations](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/coverage.md)

## 5. Qwen dataset, training and evaluation

### 5.0 Training environment and budget

The intended student is the post-trained [Qwen3.5-9B checkpoint](https://huggingface.co/Qwen/Qwen3.5-9B). [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) can be used to smoke-test the pipeline. For training, start with text-only BF16 LoRA in a pinned Unsloth environment. Consider Axolotl if Unsloth fails the required checks or a measured constraint justifies the change. Verify the actual model revisions, terms and dependencies before use. [T1 checkpoint evidence](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/compute.json) · [Unsloth guide](https://docs.unsloth.ai/models/qwen3.5/fine-tune) · [Axolotl guide](https://docs.axolotl.ai/docs/models/qwen3.5.html)

For a separately authorized RunPod smoke test, consider 24 GB for the 4B model and 48 GB for the 9B model. Size the actual run from measured peak memory and token throughput on representative French legal inputs, including long inputs. Pin the image, GPU and driver, CUDA, framework, trainer, tokenizer and template. Use an approved region and access controls appropriate for the data. Obtain a dated regional quote and owner-approved total cap covering setup, evaluation, checkpointing, storage and transfer. Record actual consumption, verify downloaded checkpoints and terminate the Pod after use. This plan authorizes neither cloud setup nor spending. [RunPod fine-tuning guide](https://docs.runpod.io/fine-tune) · [RunPod pricing](https://www.runpod.io/pricing)

### 5.1 Dataset composition

For a reasoning example, use the question, facts and permitted source evidence as the model input. The target contains the reviewed T3 steps and the retained answer, including its limitations. Retain the exact source, answer and reasoning versions in provenance kept outside the model-facing text. Add qualified knowledge, application or correction examples under Section 4 where they serve the training objective. Preserve the frozen groups. Development examples are for development checks, not training.

### 5.2 Independent evaluation

Compare the post-trained base checkpoint and the fine-tuned model on the same frozen benchmark under identical inference settings. For the primary reasoning measure, give the solver the question, facts and the same permitted evidence without tools. Keep the expected answer, reasoning, review decisions and rubric on the evaluator side. A no-source test can be reported separately for retained knowledge. Keep any retrieval-augmented evaluation separate from the primary comparison.

Score the conclusion, applicability, evidence fidelity, key intermediate checks and appropriate uncertainty or abstention. Use supported deterministic checks for quotations, calculation or chronology and expert-reviewed answers where scoring depends on legal interpretation. Set the primary metric and a practical effect threshold before inspecting trained results. Report results by topic, difficulty and group with uncertainty, failure analysis and general capability retention. A null result is valid. Do not use benchmark cases, variants or answers for training, selection or tuning.

<a id="student-sft-contract"></a>

### 5.3 Qwen3.5-9B training format

| Stage | Contract and acceptance check |
| --- | --- |
| T3 · Source-linked explanation | Use the [rf-2 step shape](../schemas/reasoning-foundry-v2.json). Each step records an action, result, relevant facts, source passages and actual dependencies on earlier steps. Bind the explanation to the exact T3 case and answer. Keep any actual tool observations in the audit record. |
| T4 · Qualified SFT example | Project the input and reviewed target to conversational JSONL with `prompt: [{"role":"user","content":…}]` and `completion: [{"role":"assistant","content":…}]`. Render fact and passage IDs as citations the model can resolve. Retain provenance outside the prompt and answer. Export the visible explanation, not private reasoning or reviewer notes. |
| T4 · Tokenization and loss | Use the pinned [Qwen3.5-9B chat template](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/chat_template.jinja) with `enable_thinking=False`. Apply it once. Verify the rendered prompt IDs are an exact prefix. Mask the prompt, assistant header, empty thinking block, trailing separator and padding with `-100`. Supervise the complete answer and its end-of-message token. Inspect decoded labels from the actual trainer collator rather than assuming an assistant-only-loss flag implements this mask. [TRL loss masking](https://huggingface.co/docs/trl/sft_trainer) |
| T5 · Smoke test | Start without packing. Check short and long qualified examples, the collator, finite loss, an adapter update, GPU fit and throughput. Save and reload the adapter, verify correct termination, and use the same prompt template and stop settings in evaluation. |

Measure the complete rendered row against the provisional 32,768-token screen during qualification. Withhold overlength rows or have a shorter evidence selection independently reviewed without dropping decisive text. Set the supported runtime limit from measured GPU fit. Do not silently truncate facts, evidence or reasoning.

The CPU preflight validated prefix masking, padding and an overlength fixture on synthetic data. The pinned tokenizer maps the chat terminator to **248046** and padding to **248044**, which is also the checkpoint's configured EOS. Verify that training and reloaded inference recognize the chat terminator. The CPU check does not establish trainer-collator or GPU compatibility. [Tokenizer configuration](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/tokenizer_config.json) · [Checkpoint configuration](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/config.json)

## 6. Stage specifications and deliverables

### T1 — Scope, sources and shared contracts

**Model:** GPT-6.2 Astra / High.

Verify the active `dsly-tax-law-training` branch, HEAD, merged `main` baseline, B7 evidence, applicable AGENTS.md, actual schema/validators, source adapters and Contributors behavior. Confirm five-topic coverage, jurisdiction/date scope, expert/review path and source discovery strategy. Start with a bounded vertical slice but plan coverage of all admitted topics. Document the proposed Unsloth environment on RunPod and the controls for GPU and storage costs. Acquire a bounded authoritative source inventory under permitted access; log editions and gaps. Implement only necessary native-source support and backward-compatible difficulty/typology changes. Register Droit fiscal in Contributors and verify selection/display; establish the integration path for subsequent real records. Do not alter historical records or force a separate KF pipeline.

**Deliverables:** source/scope manifest, candidate typology seed, minimal schema/UI or adapter changes and targeted regression evidence; RunPod compatibility and cost assessment; proposed T2 scope/budget. **Gate:** existing behavior preserved; reproducible passage locators, clear source coverage, Droit fiscal visible and selectable in Contributors, and a bounded next task.

### T2 — Integrated domain knowledge and reasoning task discovery

**Model:** GPT-6.2 Astra / High.

Use Codex with authorized originals and professional typology to build the source-backed vocabulary, typed relations, legal rules, premises/conclusions, conditions/exceptions, constraints and knowledge dependencies. Capture authority, interpretation, ambiguities and missing texts. Discover tasks and verification feasibility from those assets, not historical cases. Pin the reviewed model and generation scope; reuse or refine shared concepts only with evidence.

**Expanded T2 scope and proposed launch budget.** Build on the accepted baseline in a new run. Cover all five topics with distinct documentary operations such as selecting a dated edition, tracing a statutory cross-reference, distinguishing actors or dates, and identifying missing evidence. Aim for 40–60 reviewed tasks in total, with an indicative average of 8–12 per topic. Use the actual distribution supported by the sources. The launch covers one discovery session, one independent source-review pass and up to four additional dated official editions. Budget zero expert hours, paid calls, GPU hours and external spend. Return the reviewed subset and the remaining gaps when the budget is exhausted.

Use controlled Contributors intake and isolate allowlisted inputs from historical cases and reserved groups. Freeze the independent reviewer's source findings before disclosing the candidate. Bind decisions to exact versions. For each topic record the operations, sources, knowledge, prospective difficulty, exclusions and distinct task count. Keep tax-application tasks requiring professional judgment in a queue marked **pending expert review**. Any proposed answer stays with the review material. Exclude these tasks from admitted counts, training and scored evaluation until the required expert decision and applicable qualification checks are complete.

**Deliverables:** rf-2 sources/passages/vocabulary/knowledge/model/tasks, coverage matrix, scope exclusions and review decisions; per-topic task, difficulty and operation coverage and proposed case/benchmark counts, review capacity and generation budget. **Gate:** independent source/semantic review of admitted generation scope; valid model pins and no unsupported rules admitted. Expert approval where legal interpretation requires it; unresolved material may be excluded without blocking unrelated scope.

<a id="t3-cases-and-reasoning"></a>

### T3 — Cases, answers and reviewed reasoning

**Model:** GPT-6.2 Astra / High.

Use the accepted cumulative review release `20261207-t3-001` / `expansion` as the source for all **23 nonsealed cases**. Keep the **18 cases in training groups and five in development groups** in their frozen splits, including base cases and their variants. Keep the **nine sealed cases** and their answers off the worker allowlists and out of Foundry. Use only the admitted task or model where needed and the case's listed editions. [Case lineage and split](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/split-manifest.json) · [T3 review protocol](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/protocol.md)

1. **Prepare the complete case.** For this edition, keep the existing facts, question and answer. Add steps using the [rf-2 step shape](../schemas/reasoning-foundry-v2.json): an action, result, relevant facts, exact source passages and any earlier steps it actually relies on. Do not infer dependencies from display order or copy the same citations into every step. Preserve the answer's conclusion, alternatives, missing facts and limitations. For future cases, the author prepares the answer and steps together.
2. **Review independently.** Before seeing the answer or explanation, a separate reviewer solves the case from its question, facts and admitted originals, then freezes the findings. In the comparison pass, review the complete case, including whether the conclusion follows, whether each cited passage supports the relevant step, and whether the step dependencies hold. Check calculations or dates where independently supported. Record decisions against the exact answer and explanation versions. Correct substantive errors in a new version and review it again. Hold questions that need tax expertise.
3. **Publish the reviewed edition.** Write a fresh `YYYYMMDD-t3-cases-001` lot. Include the consultation catalog in `foundry-cases-1` format, reviewed answers and explanations, a version and digest for each component, source and group provenance, decisions and coverage checks. Link unchanged records by their original version and digest. In Foundry, show the answer, prior steps and source passages together for authorized reviewers. Keep opinions attached to the answer version they target and keep documentary review, expert validation and training eligibility distinct.

**Gate:** all 23 cases have a reviewed complete record or an explicit hold. Provenance, dependency order, passage resolution, split isolation, permissions and browser behavior pass. Only reviewed content is presented as such. Stop before training-data qualification.

### T4 — Training-data qualification and export

**Model:** GPT-6.2 Sol / High. **Independent release reviewer:** GPT-6.2 Astra / High.

Qualify the exact T3 case, answer and reasoning versions for the intended student and use. Examine documentary decisions, applicable source and provider rights for the exact versions and derivatives, expert decisions where required, split isolation, duplicates, version dependencies and the [student projection, masking and length checks](#student-sft-contract). Keep development and sealed evaluation material out of training. Preserve the six outstanding expert referrals wherever they affect eligibility. An application opinion or a demo deposit is not release clearance.

Announce training eligibility only after independent release clearance and an authorized Production decision. Preserve the training refusal safeguard until an eligible release passes its replacement checks. Keep incorrectly reasoned examples out of positive targets.

**Deliverables:** an eligibility ledger, exact-version release manifest, and an export only if eligible. Count topics, tasks, cases, examples and tokens. **Gate:** independently reviewed rights, expert decisions where required, integrity, split checks and authorized training use. Zero eligible rows is a valid result.

### T5 — Qwen fine-tuning and independent evaluation

**Model:** GPT-6.2 Astra / High.

After a qualified release and separate compute authorization, pin the model, trainer, infrastructure and budget. Run the [training smoke test](#student-sft-contract) on a bounded representative subset of qualified training rows. Select the sequence cap from measured fit. Freeze the scoring protocol and compare the model before and after fine-tuning on the same sealed benchmark under the conditions in Section 5.2.

**Deliverables:** dataset and model pins, reproducible configurations, adapters, runtime and cost evidence, benchmark results and limitations. **Gate:** reproducible training and independently scored evaluation without leakage. Record where the model did or did not improve. Do not deploy or publish without a separate decision.

## 7. Operating protocol, acceptance and adaptive handoff

- The **Model:** field specifies the recommended Codex model and reasoning effort for the assigned stage, not a mandatory dependency. Use High by default as specified; reserve Extra High for difficult legal interpretations, architectural decisions or unresolved verification failures. Adjust for availability and task complexity, and record the actual model, effort and any deviation (or `unverified` if unknown). Record the explanation author separately from the engineering and review sessions, even when both use Astra. Separate author and reviewer sessions and retain their access boundaries; agent review does not replace required human legal expertise.
- Run one assigned primary stage per Codex session, with bounded repair or continuation only when necessary. Use the existing B1–B7 isolation, review, versioning and contribution controls; inspect actual code and local evidence rather than trust prior model reports. No automatic progression or new budget from an accepted gate.
- Close routine engineering gates using concrete tests and artifacts in the same session. Use independent review for admitted source interpretations, case and reference correctness and final training release; expert legal decisions and owner permissions cannot be self-certified. Do not require separate owner review for every successful engineering step. Reserve `pending_review` for a named outstanding mandatory decision. Minor nonblocking improvements become follow-ups.
- A blocker must identify the failed criterion, exact affected record/version, evidence and consequence. Exclude defective records/dependents if remaining scope is valid. Repair material findings together; retest changed paths and affected controls, preserving verified evidence for unchanged dependencies. Reopen settled findings only on new evidence.
- Record every run under a new versioned path (proposed `artifacts/reasoning-foundry/tax-law/<run-id>/`); preserve immutable manifests with code revision, hashes, model/effort if known, prompts, scope and checks. Keep large artifacts/local sensitive data out of Git as appropriate. No fabricated evidence or success claims. Document skipped checks and why.
- Each session updates Section 0 (status, gate, evidence, blockers), appends Section 8, and replaces the active handoff, including a **Model:** recommendation for the next session (implementation, review or repair). If accepted, generate the next prompt from actual evidence and the next stage; if blocked, specify the missing prerequisite or bounded repair. Do not maintain a static prompt for every stage. Only the owner may approve material scope, budget, architecture or gate changes; record the decision before applying it.
- End each Codex reply with the gate result, owner next action, and exact copyable prompt from Section 0 naming the plan, stage, scope, accepted inputs, budget, deliverables and stop condition. When T5 is complete, replace the handoff with the final research disposition and evidence links. No next-stage prompt unless a separately approved follow-on exists.

## 8. Execution evidence and decisions

### 2026-12-04 — Plan proposed

- Established the implementation baseline on `main` at commit `0e29805`, following the merge of `dsly-add-reasoning-foundry`. Development will proceed on `dsly-tax-law-training`.
- Adopted an integrated, agent-driven KF/RF workflow using authoritative sources directly, without mandatory use of the `knowledge_engineering` pipeline.
- Introduced the **Droit fiscal** family, five initial topics, mixed-family scenarios, standardized difficulty levels and provisional dataset coverage targets.
- Required Contributors integration for Tax Law knowledge, scenarios, reasoning trajectories, verification judgments and expert contributions.
- Selected Qwen teacher and student models for domain specialization through post-training, with SFT as the initial method.
- Selected Unsloth and RunPod as the preferred training infrastructure, with BF16 LoRA as the initial training configuration.
- Defined six implementation stages (T1–T6), recommended Codex models and reasoning efforts, acceptance criteria and an adaptive handoff protocol.
- Preserved existing KYC/BO artifacts, evaluation reservations, provenance and training-eligibility restrictions.
- Exact scope, model checkpoints, dataset quantities, infrastructure configuration and budget remain subject to verification and approval at the relevant stages.
- No implementation or training performed. All stages remain `not_started`. Next action: execute T1.

### Session record template (copy for each completed/blocked session)

- Date / stage / session ID / role / model and effort (if known):
- Starting revision and authorized inputs/scope/budget:
- Work performed / changed files / output manifests and hashes:
- Checks and actual results / review decisions / scope exclusions:
- Limitations / blockers / follow-ups:
- Execution status / gate / permitted uses / owner decision if required:
- Consumed handoff / next action (active prompt maintained in Section 0):

<a id="t1-gate"></a>

### 2026-12-04 — T1 engineering gate accepted

- **Session and authority.** `20261204-scope-001`, interactive Codex engineering session, GPT-6 family. Exact model deployment and reasoning effort unverified. The owner sent the Section 0 T1 assignment. The supplied plan was the only untracked file at entry. Work stayed on the feature branch at the verified merge. [Consumed assignment](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/authorization.txt) · [Versioned manifest](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/manifest.json.xz) (SHA-256 `eac8b5acb0d31879c2e40688eb5670a291168191f6cbe232de40a0a7bb040726`)
- **Preservation.** Recomputed the B7 candidate hash, 35 review file hashes, 1,177 inventory record pins, six source hashes and the original release hash. The 9 dossiers in `g-attribution` and 5 in `g-suivi` remain reserved. All 21 await human expertise. SFT, process and RLVR each contain zero bytes and zero rows. No changes were made to the B1–B7 plan, AML/CFT records or a persistent user store. [Baseline receipt](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/baseline.json)
- **Source and contract decisions.** Captured eight DILA XML originals and one BOFiP HTML original. A Légifrance article GET returned HTTP 403, so acquisition used the publisher's open archive. Native XML resolves a unique named element's descendant text, with LF-normalized half-open character offsets. BOFiP needed explicit UTF-8 to preserve accents. Earlier HTML editions retain their original decoding rules. All nine sources and nine passages validate and replay locally. Fiscal scenarios, including mixed families, require a valid level. Legacy records can omit it, and `solver_input` still exposes only the public dossier. [Passage replay](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/check-passages.py)
- **Regression and interface.** All 115 targeted Foundry and Contributors tests passed, including every one of B7's 108 focused identities. Six new T1 tests and one post-B7 predecessor test account for the difference. Authenticated Chrome on a disposable SQLite database selected Droit fiscal, displayed 14 candidate typologies, zero fiscal scenarios and all 21 legacy scenarios at Non renseigné. The fictional parcel fixture matched both families at Moyen and returned zero at Facile. No browser errors were recorded. The full PostgreSQL/OCR suite was outside this targeted gate. [Test results](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/targeted-final.xml) · [Documentary browser](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/browser.json) · [Mixed-family fixture](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/mixed-fixture.json)
- **Disposition.** `completed / accepted` for engineering scope and source discovery. Five topics have dated documentary anchors, with one domestic mère-fille slice first. The run produced source and passage records. Scenario and model-target work remained for later stages. T2 remains unstarted pending owner authorization of the Section 3.5 caps. The active assignment is in Section 0.

The saved T1 baseline receipt documents the predecessor check. Replaying the full T1 scope gate requires the retired B7 inventory and its original checkout. For the current consultation app, use the standalone startup test in the [Foundry guide](../apps/reasoning_foundry/README.md).

<a id="t2-gate"></a>

### 2026-12-04 — T2 documentary gate accepted

**Decision.** `20261204-discovery-001` is `completed / accepted` for internal documentary engineering and review on `dsly-tax-law-training` at `0e2980597a892141a7e42eb2d66516d138f64a24`. The owner launched the capped T2 assignment and then chose documentary scope only. The final model is `mod-fiscal-documentaire@2`, canonical SHA-256 `da7d9814d6f2a0bd0c1be33ee853b1008bee352442425e50a65665bb8fab4fe8`. T2 manifest SHA-256 `9eb58ddf54e83982d88b1d50d612823e179b7ce21a4cf18ec9771b87beeca6db`. [Mandate](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/authorization.txt.xz) · [Manifest](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/manifest.json.xz)

| Check | Result and boundary |
| --- | --- |
| Source integrity and isolation | Replayed the T1 manifest, 36 evidence files, 11 implementation files and nine locators. A fresh reviewer read the nine originals before seeing the author's records. The author's discovery bundle contained only eight admitted XML editions and the 14 candidate tax typologies. The sandbox denied repository and network access. The two historical reserved groups were outside both data allowlists. [Isolation](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/isolation.json) · [Review protocol](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/protocol.json) |
| Controlled Contributors intake | Began with a private tax-only copy of the T1 metadata. The dated BOFiP URL remains proposal 9 awaiting a static publisher edition. Two discovery increments preserved the candidate history and linked the fiscal vocabulary to the final model. The final engineering release contains 8 sources, 14 passages, 14 typology entries, 12 vocabulary declarations, 9 knowledge items, 1 model and 5 opportunities. [Source admissions](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/intake/editions.json) · [Final release and pins](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/intake/terms/release.json) |
| Independent decisions | One source-review pass checked 69 exact versions, including six superseded versions. The initial VAT wording attached « chez le redevable » to the wrong event. The corrected term attaches it to exigibility. The reviewer supplied the exact decisions and reasons recorded through the local reviewer role. No expert hours or human legal decisions were used. [Blind reading](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/first-reading.json) · [VAT correction](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/draft-finding.json) · [Decisions](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/decisions.json) |
| Replay | Verified the 63 active catalog pins on a reopened copy, all 14 exact XML locators, the independent decisions, and the internal access boundary. All 115 targeted Foundry/Contributors tests passed. No T2 application-code change, new browser run or full PostgreSQL/OCR rerun. The run produced discovery records. Exact model deployment and reasoning effort were unverified. [Replay](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/verification.json) · [Tests](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/regression.log) |
| Next scope | Each topic has one reviewed opportunity for locating or distinguishing what the text says. The mother–daughter pilot precedes any expansion. The proposed T3 ceiling is six development dossiers and five sealed benchmark dossiers. Evidence sufficiency, legal entitlement, amounts and concrete deadlines remain excluded. T3 is `not_started / pending`. [Per-topic matrix and budget](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/coverage.md) |

The [historical replay instructions](#terminology-replay) verify this release on a disposable database copy.

### 2026-12-07 — Expanded discovery and dataset plan approved

The owner approved the plan revision. The accepted five-opportunity T2 baseline remains the starting point. The next assignment is a separately launched expanded T2 run for the first comparative experiment across the same five topics. Section 4 defines the dataset units and targets. Pending expert review is a distinct disposition for tax applications. T6 starts with a pinned subset of qualified training examples before the full comparison. This entry records a planning decision. Expanded T2 and T3–T6 await execution.

<a id="terminology-replay"></a>

### 2026-12-07 — Task terminology and historical replay

The owner selected **task** for the reusable instruction instantiated in a scenario. The French label is **Tâche**. Historical rf-2 records identify tasks with kind `opportunity` and scenarios link to them through `opportunities`. This wording change carries no new discovery or training authorization.

T1 and T2 pin the previous Contributors labels and validator messages by file hash. The baseline replay restores the original evidence to a temporary directory, verifies its hashes, and mounts the two pinned terminology files read-only.

```sh
R=artifacts/reasoning-foundry/tax-law/20261207-expanded-001
GATE="$R/../20261207-terminology-baseline/with-gate-runtime.sh"
PYTHONPATH=src "$GATE" .venv/bin/python -B "$R/replay-baseline.py"
```

<a id="expanded-t2-gate"></a>

### 2026-12-07 — Expanded T2 documentary gate accepted

**Decision.** `20261207-expanded-001` is `completed / accepted` for internal documentary engineering and review. Work ran on `dsly-tax-law-training` at `0e2980597a892141a7e42eb2d66516d138f64a24` under the owner’s Section 6 assignment. The Section 8 terminology overlays replayed the accepted baseline of 63 active records, including the five tasks and `mod-fiscal-documentaire@2` at its recorded canonical hash. [Mandate](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/evidence/authorization.txt.xz) · [Replay receipt](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/evidence/baseline.json)

| Evidence | Decision and boundary |
| --- | --- |
| Source and semantic review | The independent reviewer froze findings from eight DILA XML originals before seeing the author’s candidate. The reviewer required two corrections to the criteria for personnel expenses in CGI 39, 5. The author also added the required scope to the new reading category. All 98 final delta pins received independent decisions. Unchanged baseline approvals carry forward on their exact hashes. [Blind reading and sequence](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/review/protocol.json) · [Decisions](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/review/decisions.json) |
| Contributors engineering release | `release-d9888f208e824c7189bdc85506131a71@1` contains 155 active rf-2 records. Eight sources, 41 passages, 15 typology entries, 12 vocabulary declarations, 36 knowledge items, one model and 42 tasks. The model pin is `mod-fiscal-documentaire@3`, SHA-256 `1283dc1375bf3d47d58e307e28b287b8ff227ee04aa7aa49ce79982121863083`. The isolated local Production-mode catalog admits engineering and review uses. The six tax applications have internal referrals pending French tax expertise and are excluded from admission, scoring and training. [Release](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/intake/release.json) · [Expert queue](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/intake/expert-queue.json) |
| Coverage | The five carried tasks and 37 new instructions reach the 40–60 target. Mère-fille has 11, charges 9, déficits 9, TVA 8 and procédures 5. The two LPF articles support fewer independent documentary operations. [Task coverage](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/coverage.md) |
| Verification | The controlled request rebuilt the candidate on its allowlist. Reopening a disposable copy verified the release, decisions, XML locators, scope, access controls and expert queue. All 115 targeted regressions passed. Exact model deployment and reasoning effort were unverified. [Replay checks](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/evidence/verification.json) · [Regression log](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/evidence/regression.log) |
| Next scope | T3 remains `not_started / pending`. The costed proposal caps a documentary pilot at 20 training-group, 5 development and 10 sealed evaluation scenarios. Proposed capacity is 15 engineering hours and 10 independent review hours. Sparse held-out groups limit comparisons. T3 requires a separate owner launch using the handoff in Section 0. [Budget and comparative shortfalls](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/t3-scope.md) |

Original expanded gate manifest SHA-256 `126ee0d8fc69f98721d4e0d451f50dff19e0c3da185fbca9a5f792549c6c8ca3`. The expanded bundle and its sibling terminology snapshot are Git-ignored and must accompany another checkout. Run the terminology replay above, then verify the expanded gate.

```sh
R=artifacts/reasoning-foundry/tax-law/20261207-expanded-001
GATE="$R/../20261207-terminology-baseline/with-gate-runtime.sh"
PYTHONPATH=src "$GATE" .venv/bin/python -B "$R/verify.py"
```

### 2026-12-07 — Consolidated evidence layout

The expanded bundle now holds the historical gate evidence under `provenance/scope` and `provenance/discovery`. Its packaging manifest also verifies the original expanded gate against the files retained under `provenance/expanded`. Lossless XZ copies preserve original identifiers and byte hashes. Both release identities and the T3 handoff carry forward. [Packaging manifest](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/manifest.json) (SHA-256 `5457a0a9412ca3809295fed4b2d835e0727dec83c74c480311bbfec6371ed941`).

<a id="t3-gate"></a>

### 2026-12-07 — T3 documentary gate accepted

**Decision.** `20261207-t3-001` is `completed / accepted` for internal documentary engineering and review. The feature branch remained at `0e2980597a892141a7e42eb2d66516d138f64a24`. The expanded T2 replay verified 155 active records, all 42 documentary tasks and the model hash. The owner launched the capped T3 assignment. Both authors and the independent reviewer used separate Codex sessions. Exact deployment and reasoning effort were unverified. [Consumed assignment](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/authorization.txt) · [Baseline receipt](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/baseline.json) · [Access and review protocol](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/protocol.md)

| Gate evidence | Result |
| --- | --- |
| Split and pilot | Froze nine training families, five development families and nine evaluation families before derivation. The domestic mère-fille pilot cleared blind review on seven dossiers, source checks, worker isolation and authenticated Contributors access before expansion. [Frozen plan](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/split-freeze.json) · [Pilot decision and timing](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/pilot-gate.json) |
| Independent decisions | The reviewer solved from facts and dated DILA XML before receiving references. Initial review requested repairs to 3 pilot pins and 6 expansion pins. The release binds 64 accepted decisions to the final hashes. Six expert applications stay outside the release. [Pilot decisions](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/review/pilot/decisions.json) · [Expansion decisions](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/review/expansion/decisions.json) |
| Benchmark and coverage | Each of the 32 cases has a checked reference. Nine sealed cases in nine families have an independent scoring rubric and immutable hash reservations. LPF supplies three distinct families after overlap screening. The Section 4 minima still require 132 training-group cases and 141 evaluation cases. One or two evaluation groups per topic cannot support a topic-level comparison. [Coverage and power limits](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/coverage.md) · [Case lineage](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/split-manifest.json) · [Benchmark seal](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/benchmark/manifest.json) |
| Contributors and isolation | The ordinary catalog shows 23 nonsealed scenarios. The reviewer catalog also exposes their references. Both omit the evaluation dossiers and references from listings and direct reads. Chrome exercised the French taxonomy and level filters, scenario detail and reviewer navigation. The legacy 21-case and mixed-family checks passed, as did all 115 targeted regressions. The full PostgreSQL/OCR suite was outside this gate. [UI evidence](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/expansion-browse.json) · [Reviewer access](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/expansion-review.json) · [Split-only mounts](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/expansion-worker-views.json) |
| Outputs | The run produced 32 checked documentary scenarios and no training examples, exports or model scores. |

Run manifest SHA-256 `5831e17b28217365a179a9bda9ebed5c76ebd47b836b0102019735d85902c555`. The private T3 archive and active T2 source bundle stay outside Git. A new checkout needs both bundles at the documented paths to run T3. The active assignment is in Section 0.

```sh
R=artifacts/reasoning-foundry/tax-law/20261207-t3-001
GATE=artifacts/reasoning-foundry/tax-law/20261207-terminology-baseline/with-gate-runtime.sh
PYTHONPATH=src "$GATE" .venv/bin/python -B "$R/verify.py"
```

### Historical case release and sealed benchmark

The cumulative T3 input and its frozen benchmark are kept in the private lot
`artifacts/reasoning-foundry/tax-law/20261207-t3-001`. The nine sealed cases
remain available for offline evaluation. For the historical replay, use the
pinned runtime versions and the active T2 lot beside it. The current T4 and T5
status is recorded in [Section 0](#0-status-and-next-session). [Benchmark manifest](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/benchmark/manifest.json)

### 2026-12-10 — T3 scope and handoff agreed

The next T3 edition covers the complete case, answer and source-linked reasoning. Independent review checks the answer and its steps together. The 23 nonsealed cases are retained and the nine sealed evaluation cases are unchanged. Documentation and artifact navigation are ready for an owner launch. No run or training-data qualification was started.


<a id="t3-complete-gate"></a>

### 2026-12-10 — Complete T3 consultation edition accepted

The fresh reviewer froze solutions for all 23 dossiers before comparison. Nineteen triples passed on first review. Four passed after correction. The cases retain their original versions and hashes. The answers for `df-06b`, `df-07a` and `df-21b` advanced to version 2. The explanation for `df-01a` corrected the attribution of a signature. The six separate T2 tax applications remain pending expert review. [Coverage](../artifacts/reasoning-foundry/tax-law/20261210-t3-cases-001/coverage.json) · [Version-specific decisions](../artifacts/reasoning-foundry/tax-law/20261210-t3-cases-001/review/decisions.json)

Foundry and the read-only inspector ran from a separate checkout with access to the original archive denied by the kernel. Chrome exercised the 69 steps, their fact and dependency links and cited passages, and a disposable opinion on `ref-df-06b@2`. The package includes all eight original editions and resolves 41 passages. Of 119 targeted regression tests, 115 passed. Four historical tests could not create a Bubblewrap namespace on this host. [Gate and evidence](../artifacts/reasoning-foundry/tax-law/20261210-t3-cases-001/gate.json) · [Regression results](../artifacts/reasoning-foundry/tax-law/20261210-t3-cases-001/evidence/regression.json)

<a id="t4-qualification-gate"></a>

### 2026-12-11 — T4 qualification completed, release withheld

The T3 manifest matched its acceptance receipt and all 23 exact triples replayed. The 18 training cases stayed in their nine frozen groups. Five development cases were excluded and the nine sealed cases and answers were not opened. Local Qwen projection, masking and length checks passed for all 18 training cases. The reference CPU collator does not establish Production trainer compatibility. [Checks](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/audit-checks.json) · [Coverage](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/coverage.json)

Zero rows qualified. The project training rights, binding provider evidence, required expert decisions, independent release clearance and authorized Production training decision are unresolved. The six T2 referrals stay open. The refusal safeguard is unchanged. No export, paid usage or T5 work. Run manifest SHA-256 `eed68598b890c8edd9f265b9cebe0d59f0e1199c7f17bda7f420d2015044c6dc`. [Consumed owner assignment](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/owner-assignment.txt) · [Gate](../artifacts/reasoning-foundry/tax-law/20261211-t4-qualification-001/gate.json)
