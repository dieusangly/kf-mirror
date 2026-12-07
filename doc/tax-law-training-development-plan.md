# Tax Law — training development plan and handoff

**Revision:** 7 December 2026 — T4 readiness assessed  
**Status:** T3 accepted for internal documentary engineering and review. T4 teacher generation blocked · **Audience:** project owner, Codex sessions, Tax Law experts  
**Companion:** [Reasoning Foundry development plan (B1–B7)](reasoning-foundry-development-plan.md)

## 0. Live dashboard and active handoff

This file is the single maintained implementation plan, status tracker and handoff for T1–T6. Preserve the completed B1–B7 plan. Keep detailed evidence in versioned run artifacts; append decisions to Section 8 and replace the single active handoff below after every session.

**Verified starting point.** Local `dsly-tax-law-training`, `main` and their origin-tracking refs pointed to merge `0e2980597a892141a7e42eb2d66516d138f64a24` with second parent `da608f4`. Work ran on the feature branch. B7's internal demonstration decision, 21 scenarios, 14 evaluation reservations and three empty training exports replayed against the retained evidence. [Baseline check](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/baseline.json)

**Current stage.** T4 teacher generation is blocked after the [zero-spend readiness decision](#t4-readiness). T3 closed with 32 versioned French documentary scenarios and 32 independently checked references at 31 December 2024. Of the 42 reviewed tasks on `mod-fiscal-documentaire@3`, 23 have scenarios across five topics. Training-group, development and sealed evaluation contain 18, 5 and 9 cases respectively. Contributors exposes 23 nonsealed cases. Six expert applications await review. Qualified training examples remain at zero. [T3 manifest](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/manifest.json) · [Coverage and shortfalls](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/coverage.md) · [Private Contributors replay](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/README.md) For the combined local catalog, use the [standard Contributors launcher](../apps/contributors/README.md#essai-local).

| Stage | Execution status | Gate | Evidence / decision / blocker |
| --- | --- | --- | --- |
| T1 — Scope, sources and shared contracts | completed | accepted | [T1 gate and replay](#t1-gate). Internal engineering and review only |
| T2 — Initial discovery | completed | accepted | [Five documentary tasks](#t2-gate), one per topic |
| T2 — Expanded discovery | completed | accepted | [42 documentary tasks, six expert referrals](#expanded-t2-gate) |
| T3 — Scenarios, references and independent benchmark | completed | accepted | [Documentary gate](#t3-gate), 23 frozen groups and nine sealed evaluation cases |
| T4 — Reasoning trajectories and verification | blocked | blocked | [Readiness NO-GO](#t4-readiness). Downstream rights, independent review capacity, hosting region and compute approval outstanding |
| T5 — Training-data qualification and exports | not_started | pending | Requires T4; current training gate remains closed |
| T6 — Qwen SFT and experimental evaluation | not_started | pending | Requires qualified data, frozen benchmark and authorized Unsloth/RunPod compute |

Execution statuses: `not_started`, `in_progress`, `completed`, `blocked`. Gate decisions: `pending`, `pending_review`, `accepted`, `rejected`, `blocked`. Acceptance of engineering work is not expert approval, training eligibility, permission to spend or publication authorization.

### Active next-session handoff

**Model:** GPT-6.2 Astra / High.

**Owner next action.** Supply the applicable provider and downstream rights decision, a named independent reviewer with 1.5 hours reserved, the approved Secure Cloud site and its quote, and a decision on the proposed $6 total / 2 GPU-hour pilot cap. Then use this prompt for a paper reassessment. [Costed decision](../artifacts/reasoning-foundry/tax-law/20261207-t4-readiness-001/decision.md)

```text
Read doc/tax-law-training-development-plan.md and applicable AGENTS.md. On dsly-tax-law-training, reassess the blocked T4 decision using the owner-supplied rights, reviewer, region, quote and cap evidence. Use accepted T3 run 20261207-t3-001, mod-fiscal-documentaire@3 and only the 18 training-group inputs and their listed originals. Return one updated costed go/no-go for the four-candidate pilot. Budget zero spend, paid calls, GPU hours, expert hours and new editions. Stop before provisioning, teacher generation, T5 or training.
```

## 1. Mission and scope

Extend the existing Foundry to generate and qualify Tax Law knowledge and reasoning data to specialize an already post-trained Qwen reasoning LLM through SFT (including off-policy sequence distillation), without dedicated mid-training. Demonstrate whether structured domain knowledge and reasoning supervision improve learned capabilities, not merely the performance of a tool-augmented assistant.

- Family: **Droit fiscal**, alongside KYC, BE and the existing Articulation du KYC et du BE. French jurisdiction and French-language scenarios first. Proposed initial scope: five complementary French corporate-tax topics (Section 3.1). Validate their source completeness, verification feasibility and expert availability at T1. Use a single-topic vertical slice only to debug the engineering workflow before expanding to all admitted topics for the first comparative training experiment.
- Build a reusable workflow for future Tax Law topics and mixed-family scenarios. Target meaningful coverage across the initial topics; add further topics and cross-domain scenarios incrementally. Do not attempt all French Tax Law in one batch. Droit fiscal and its generated scenarios must be accessible in the existing Contributors UI.
- Produce qualified knowledge QA, rule applications, reasoning trajectories, verification/correction examples and an independent benchmark. Prepare preference and executable-reward data only where supported; DPO, RL/GRPO and OPD are follow-on work, not mandatory for the first proof of concept.
- Codex is the engineering/orchestration agent. Qwen is the intended training model family. Distinguish the agent implementing the pipeline from the model authoring training targets and the student being trained.
- No foundational retraining, CPT, new generic ontology platform, mandatory graph database, autonomous job service or public deployment. No modification of accepted historical AML/CFT artifacts or expansion of their permitted uses by implication.

## 2. Architecture and reuse

```text
Authoritative native sources + typology + admitted expert contributions
                              |
                 Agent-driven Foundry (Codex)
                  /                         \
   KF: domain knowledge model       RF: tasks, scenarios,
   vocabulary, rules, evidence      references, trajectories, judgments
                  \                         /
                Reviewed versioned rf-2 assets
                              |
     Training-data qualification, splitting and export
                              |
          Qwen student post-training (Unsloth on RunPod; SFT first)
                              |
          Independent evaluation without tools
```

KF and RF are complementary logical capabilities, not mandatory separate execution pipelines. Use the proven raw-source-first workflow of B2–B5. Codex may iterate between knowledge modelling and scenario design, but pin and review the model admitted for a batch before producing dependent references. Revisions must trigger dependency-aware reassessment. Keep structured knowledge distinct from scenario facts, candidate answers and judgments, even when generated by the same agent.

| Existing asset | Reuse / minimal extension |
| --- | --- |
| `schemas/reasoning-foundry-v2.json`, `reasoning_foundry/contracts.py` | Source, vocabulary, knowledge, model, typology, scenario, reference, trajectory, judgment, review and release contracts; extend compatibly where needed |
| `reasoning_foundry/sources.py` | Preserve originals and exact passage locators; add native XML/other adapters only when needed |
| `trajectories.py`, `trace_checks.py`, `verification.py` | Isolated solver inputs, supported checks, versioned verifier backends; add Qwen generation and tax-specific checks |
| `reasoning_engine/runtime.py` | Optional checked symbolic execution under supported semantics; not a mandatory legal reasoning engine |
| Contributors and `extensions.py` | Reuse admission, scoped work requests, manual agent execution, reviews, corrections, versioning and controlled releases; expose Tax Law families, scenarios, difficulty and eligibility in the existing UI |
| `knowledge_engineering/`, `retrieval/` | Optional for difficult documents, indexing or matched experimental evidence; not prerequisite to Tax Law modelling |
| New training-data layer | Model-independent builders, qualification, split validation, manifests and export adapters. Choose smallest fitting package after inspecting repo. Keep Qwen trainer/configuration separate from core RF. |

Do not duplicate a working service or require an exhaustive ontology. Prefer native XML/HTML/JSON from publishers; preserve immutable originals and reproducible locators. Structured digital documents are not themselves a legal knowledge model.

## 3. Tax Law typology, sources and difficulty

### 3.1 Typology

Keep the existing four dimensions (`family`, `topic`, `category`, `problem`), with versioned references and semantic definitions. Initial candidate entries:

| Dimension | Example |
| --- | --- |
| Family | Droit fiscal |
| Topic (Sujet) | Régime mère-fille; déductibilité des charges; déficits fiscaux; TVA — droit à déduction; procédures fiscales |
| Category (reasoning operation) | Qualifier, documenter, calculer, dater, rapprocher; add exception/verification categories only if not covered |
| Problem | Determine eligibility; handle exclusions; select applicable edition; calculate consequence; identify missing facts |

Proposed initial coverage (professional topics, not a claim of exhaustive legal coverage):

| Sujet | Candidate tasks and reasoning operations |
| --- | --- |
| Régime mère-fille | Eligibility, participation, holding periods, exclusions and fiscal consequences |
| Déductibilité des charges | Qualify expenses, distinguish deductible/non-deductible amounts, evidence, exceptions |
| Déficits fiscaux | Determine eligible losses, apply carry-forward/carry-back rules, limits and dates within scope |
| TVA — droit à déduction | Eligibility, exclusions, mixed activities, deductions and calculations |
| Procédures fiscales | Deadlines, procedural prerequisites, evidence and consequences of missing information |

For each topic, discover distinct professional tasks from the actual admitted sources and expert needs; map reasoning operations, difficulty, rules and exceptions. T1 may propose a replacement topic or a narrower scope for owner approval if rights, source completeness or review capacity are insufficient. Expansion candidates: fiscalité internationale, fiscalité des groupes and fiscalité patrimoniale; admit mixed-family tasks only when both legal domains are adequately sourced and reviewed. Do not hard-code an exhaustive topic list. Allow multiple family references where reasoning genuinely crosses domains. Retain `ty-liaison` and historical IDs; do not migrate past scenarios merely to eliminate the existing mixed family. New Tax Law + KYC/BE scenarios may cover tax residence evidence, shareholding or cross-border structures. Distinguish AML beneficial ownership from tax-treaty beneficial ownership and each applicable legal regime. Shared vocabulary requires explicit semantic equivalence, not label similarity.

### 3.2 Niveau

Keep existing free-text `complexity`; add scenario metadata `difficulty_level` with enum `facile`, `moyen`, `difficile` (display label Niveau: Facile/Moyen/Difficile). Required for newly generated Tax Law scenarios; legacy records remain valid without it and display Non renseigné. If strict rf-2 validation cannot be extended compatibly, use a versioned compatible contract or explicit migration; do not rewrite old hashes. Validate export/UI support where applicable.

| Niveau | Assignment rubric |
| --- | --- |
| Facile | Direct application, few conditions, clear evidence |
| Moyen | Linked conditions/rules, an exception, temporal issue or nontrivial calculation |
| Difficile | Interacting regimes, multi-hop dependencies, competing interpretations or substantial evidence/temporal complexity |

Assign a difficulty level to each scenario. Record the rationale in `complexity`, review the level without using student success as the definition, and report actual difficulty empirically during evaluation. No forced balance at the cost of legal realism. Keep difficulty and internal answer-bearing metadata outside blind solver inputs unless expressly part of the task.

### 3.3 Source inventory

| Source | Intended use |
| --- | --- |
| [Légifrance](https://www.legifrance.gouv.fr/) | CGI, LPF, laws, regulations, versioned articles and cross-references |
| [BOFiP-Impôts](https://bofip.impots.gouv.fr/) | Administrative doctrine and examples, distinct from statutory authority |
| [Conseil d'État](https://www.conseil-etat.fr/) / administrative justice open data | Relevant jurisprudence and interpretive scope |
| [EUR-Lex](https://eur-lex.europa.eu/) | EU law and judgments when necessary |
| Admitted expert contributions | Realistic scenarios, interpretation and corrections; anonymize or synthesize facts |

At acquisition, verify exact editions, authority, publication/effective dates, applicability, original URI, bytes/hash, locator semantics, permitted access and reuse (engineering, training, distribution separately). Resolve relevant cross-references and transitional provisions. Do not assert current consolidated law from an incomplete snapshot. Record explicit gaps and exclude unsupported applications. Verify source and provider terms before training use; public accessibility is not sufficient.

### 3.4 Contributors UI (required)

Reuse the existing authenticated Contributors app, its catalog, admission, review and release contracts. Do not create a separate tax application. T1 registers the Droit fiscal family in the authorized catalog and verifies that it can be selected/displayed; T2–T4 progressively integrate the actual versioned knowledge model, tasks, scenarios, references, trajectories and judgments via the existing controlled intake and release workflow. T5 displays training eligibility and release decisions; no training approval is implied by UI visibility.

Required behaviors:
- Browse and filter by Famille, Sujet, Catégorie, Problème and Niveau, including scenarios associated with multiple families; preserve legacy KYC/BE/liaison behavior and show Non renseigné for legacy difficulty.
- Scenario detail includes the task, facts, applicable source editions and provenance, difficulty/complexity, permitted references, reasoning explanations, verification judgments and expert review status. Respect role and use permissions; sealed benchmark references, reserved evaluation scenarios and restricted artifacts must not leak into solver/training exports or unauthorized views.
- Reuse contribution submission, corrections, scope authorization, versioned review and incremental updates; retain Demonstration/Production separation and explicitly distinguish engineering/demo, expert validation and training eligibility. No hard-coded fiscal taxonomy or mock data presented as actual output.
- Add focused schema, HTTP/storage and browser tests where changed. T3 acceptance requires actual admitted Tax Law scenarios browsable/filterable; T4 acceptance requires trace/judgment visibility for authorized reviewers; T5 tests the training eligibility and release boundaries end-to-end. Use synthetic fixtures for negative/security tests. If the current checkout already satisfies a requirement, demonstrate it rather than reimplementing it.

### 3.5 T1 scope, rights and discovery budget

The reference date is **31 December 2024**, for a domestic company in metropolitan France, working in French. Use the date of the relevant distribution, expense, tax period or procedural act when testing applicability. The first slice is a domestic, non-group distribution to a company subject to IS. T2 first checks the title and holding evidence and the applicable edition. The full five-topic coverage remains a discovery objective.

| Topic | Editions captured for the reference date | First question and limits |
| --- | --- | --- |
| Régime mère-fille | CGI 145 and 216, DGFiP BOI-IS-BASE-10-10-10-10 of 26 June 2024 | Which facts about the parties and titles are missing? Check exclusions, cross-references and transitions before admitting a rule. Groups, restructurings and cross-border distributions are outside the slice. |
| Déductibilité des charges | CGI 39 and 209 | Examine work performed, amount and supporting evidence for personnel expenses. Expert assessment of reasonableness is outstanding. Interest limits, provisions and depreciation are outside the slice. |
| Déficits fiscaux | CGI 209 and 220 quinquies | Distinguish direction of report, available profit and election dates. Prior elections, special regimes and reorganizations need additional evidence. |
| TVA — droit à déduction | CGI 271 | Tie a domestic purchase to use, invoice and tax period. Before calculating a deduction, resolve CGI 269/289, annexe II 205–207 and applicable EU provisions. Mixed-use coefficients remain excluded. |
| Procédures fiscales | LPF L57 and L11 | Identify the act, receipt and extension request. Check R*57-1, service, non-working days and applicable case law before deciding timeliness or procedural consequences. |

**Source evidence.** DILA's 8 November 2026 LEGI stock yielded eight original XML articles. The member index records the edition IDs and half-open validity intervals. The rf-2 records convert finite ends to inclusive last days and omit the open-ended sentinel. Publication dates for the legislation and transition-specific effects require checking against the amending acts. The ninth original is administrative doctrine with an explicit publication date. One exact passage per edition supports locator testing. Article coverage alone cannot establish that an application is correct. Conseil d’État, EUR-Lex and expert contributions are discovery leads with zero retained items. [Archive members](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/members.json) · [rf-2 records](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/sources-passages.json) · [Passage replay](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/passages.log)

| Dependency | Engineering and review | Training | Distribution |
| --- | --- | --- | --- |
| DILA LEGI articles | Public LEGI archive under Licence Ouverte (`fr-lo`). Keep DILA attribution, edition and update date. | Source licence recorded. End-to-end eligibility unqualified. | Conditional source reuse. Project release unauthorized. |
| DGFiP doctrine | Retain BOFiP-Impôts credit and publication date under paragraph XIV. The open dataset lists Licence Ouverte 2.0. | Commentary, third-party material and downstream authorship require separate qualification. | Attributed commentary reuse is conditional. Site assets are outside scope. |
| Candidate metadata, Codex-derived records, expert submissions | T1 authoring authorized for internal engineering and review. No expert submission or grant received. | Blocked across the dependency chain. The applicable provider agreement and target-model rights remain unverified. | No project distribution authorized. |

The machine-readable matrix binds each decision to its editions. An independent reviewer must derive source findings from allowlisted originals before seeing the author's model. Route ambiguous legal interpretations to a qualified French tax expert through Contributors. Record the actor, exact versions, purpose and decision. T1 has zero expert commitments and zero interpretations admitted for generation. [Rights matrix](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/scope-rights.json) · [DILA terms](https://www.data.gouv.fr/datasets/legi-codes-lois-et-reglements-consolides) · [DGFiP terms](https://bofip.impots.gouv.fr/footer/mentions-legales)

**Catalog and intake.** The 14 rf-2 candidates comprise one family, five topics, five problem descriptions and three tax-specific operations. The B2 definitions of Calculer, Dater and Rapprocher refer to ownership or vigilance. T1 gives their fiscal counterparts distinct IDs. Qualifier and Documenter are possible semantic matches for T2 review. The family is selectable in Explorer before there are fiscal scenarios. Candidate entries are read-only and outside the release. The existing submission form accepts targetless typology proposals. Qualification, version-bound work requests, manual intake, review and an authorized release make actual records eligible for association. No proposal grants access to a protected result. [Versioned seed](../config/reasoning-foundry-typology-candidates.json) · [Browser check](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/browser.json)

For T2, use the authorized original-byte bundle offline. The uploader accepts native XML via the existing source qualification path. For a publisher HTML page with active elements, use the dated URL for proposal and obtain a permitted static publisher edition for Contributors admission. Bind that edition and recompute its passage pins. T3 must test real released scenarios, including mixed-family metadata and difficulty. T4 must verify authorized trace and judgment detail for the actual versions. T5 must check eligibility and release decisions. Keep benchmark assets outside catalog and worker allowlists. Dataset and release actors retain the existing Demonstration/Production separation.

**Original budget for the T2 baseline.** One discovery session, one independent source-review pass and at most two hours of owner-supplied French tax expertise if available. Allow up to four additional dated official editions, 20 additional passage pins, 12 candidate knowledge items and two tasks per topic, ten total. These are ceilings. Prepare per-topic operations, levels, independent-group coverage and proposed scenario/benchmark counts for T3. Narrow or withhold any unreviewable scope. Incremental monetary budget is zero, including teacher calls and cloud compute. Section 6 sets the proposed budget for expanded discovery.

## 4. Dataset design

Use these terms in the plan, Contributors labels, implementation documentation and new reports. The French Contributors interface displays **Tâche**. The rf-2 field names below identify the corresponding stored data. [rf-2 schema](../schemas/reasoning-foundry-v2.json)

| Term | Meaning |
| --- | --- |
| Topic | Subject area, such as régime mère-fille. A typology entry with dimension `topic` identifies it. |
| Task | A reusable instruction supported by versioned knowledge. The rf-2 record kind is `opportunity`. Its `question` field describes what to do. The typology dimension `problem` classifies it. Count distinct tasks by task, excluding paraphrases and superseded versions. |
| Scenario | Concrete facts and one fixed instance of a task, stored in `scenario.input.facts` and `scenario.input.task`. Each scenario belongs to a split group. |
| Model input | The material the model receives for a task, including any supplied facts and permitted source excerpts. |
| Training example | One model input paired with one approved target answer for supervised fine-tuning. Unsloth receives qualified training examples. |

All dataset rows must derive from versioned, qualified assets, with a manifest mapping row IDs to source editions, knowledge/reference/trajectory versions, review and rights decisions, generation method/model and split group. Keep provenance metadata separate from model-facing text; record dates in legal model inputs where relevant. Include both knowledge acquisition and reasoning tasks because the planned post-training does not include continued pre-training (CPT).

| ID | Dataset | Origin and target | Use |
| --- | --- | --- | --- |
| D1 | Knowledge QA | Qualified definitions, rules, relationships, exceptions, applicable editions | SFT; closed-book and contextual variants |
| D2 | Rule applications | Facts + individual rules; positive, negative, boundary and unknown outcomes | SFT |
| D3 | Professional reasoning | Scenarios + independently checked observable solution steps and conclusions | SFT / off-policy sequence distillation |
| D4 | Verification/correction | Real or controlled erroneous answers, localized error, supported correction | SFT; process labels where qualified |
| D5 | Preference pairs | Same model input, accepted and demonstrably inferior answer with rationale | Optional DPO later |
| D6 | Verifiable tasks | Model input, independent executable checker and reference under declared semantics | Optional RLVR/GRPO later |
| BENCH | Independent evaluation | Held-out knowledge, application, compositional, counterfactual and correction tasks | Evaluation only, never training |

Produce model-independent canonical records first, then conversational SFT and optional preference/reward formats. Do not export invalid trajectories as positive targets; distinguish unsupported verification from incorrect reasoning. Natural-language legal judgments require qualified expert review; exact quotation or arithmetic correctness does not certify legal applicability. No hidden chain-of-thought extraction: generate explicit professional solution explanations and observable checkpoints.

One task can yield several scenarios with different facts. A scenario can supply multiple training examples for its fixed task, such as a closed-book model input and a model input with the source excerpt. If the task changes from identifying a date to correcting a proposed date, create a second, linked scenario. Assign related scenarios and their training examples to the same split group. Knowledge training examples can also come directly from reviewed sources.

**Scale and coverage:** debug one small independently reviewed vertical slice before multi-topic generation. Proposed planning targets for the first comparative training experiment and later expansion (not quotas, power estimates or acceptance thresholds):

| Measure | First comparative experiment (T6) | Later expansion |
| --- | ---: | ---: |
| Admitted topics | 5 | 8–10 |
| Distinct admitted tasks | 40–60 | 100–200 |
| Training scenarios including variants | 150–300 | 500–1,000 |
| Qualified training examples per full reasoning arm | 1,000–3,000 | 5,000–10,000 |
| Independent evaluation scenarios | 150–250 | 300–500 |

The five baseline tasks count toward the first column of targets if they remain in the reviewed scope. The original 11-scenario proposal (six development, five evaluation) can exercise the workflow. It contributes zero training scenarios as allocated. Expanded T3 must budget for training scenarios explicitly. The totals have no fixed conversion ratio.

T2 proposes a per-topic coverage matrix and feasible batch/budget with distinct task counts, levels, positive/negative/boundary/unknown outcomes, legal editions, operations, expert workload and train/dev/test group counts. T3 freezes actual group allocations before derivations. Avoid artificially inflating counts through paraphrases or many variants of a few templates. Benchmark size must be justified by independent-group diversity and power analysis, alongside the scenario count. Each topic must have useful held-out coverage; report sparse strata and limit claims accordingly. D1–D4 should be represented; choose a measured token mixture and keep knowledge/retention budgets matched across E3/E4. Do not scale beyond qualified review capacity; run a smaller exploratory experiment with explicit limitations if targets cannot be met. Count distinct rules, tasks, split groups, scenarios, training examples and processed tokens per arm. No unreviewed content or reserved groups may fill a quota.

## 5. Qwen post-training and experimental protocol

Candidate checkpoints (reverify official model cards, licenses, exact revisions and compatibility before use):

| Role | Checkpoint |
| --- | --- |
| Pipeline smoke test | [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) |
| Primary student | [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), post-trained checkpoint, not Base |
| Primary teacher | [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) |
| Fallback | Qwen3-8B student if compatibility or cost warrants an owner-approved change |

Use Codex for engineering, discovery and permitted authoring. Confirm whether its applicable provider agreement allows model-training use of outputs and derived assets. If unresolved or prohibited, keep them in engineering/review only; re-author training assets independently using a permitted Qwen teacher or authorized experts, with lineage demonstrating no restricted-output dependency. Do not assume changing the final answer generator clears upstream restrictions. Freeze the same permitted teacher and review policy for comparison arms.

Use a separate pinned training environment: **Unsloth preferred**, with its compatible Transformers, Datasets, PEFT and TRL dependencies; use a compatible Qwen inference backend (e.g. vLLM, SGLang or Transformers) for teacher generation. Validate the official chat template, observable reasoning format, target loss mask, truncation and teacher/student tokenization. Start with **BF16 LoRA SFT for Qwen3.5**, not default QLoRA: Unsloth's Qwen3.5-specific guide cautions against 4-bit training due to quantization differences. QLoRA is an optional measured alternative with a matched quantized baseline and explicit quality/retention checks. Full-parameter training only if justified. Record checkpoint hashes/revisions, data hashes, package versions, prompts, hyperparameters, seeds, token counts, hardware, runtime and actual cost. No paid calls or compute without explicit budget approval.

### 5.0 RunPod training and inference

| Workload | Preferred environment (candidate, verify at execution) |
| --- | --- |
| Qwen3.5-4B development SFT | RunPod 24 GB GPU, BF16 LoRA |
| Qwen3.5-9B main student SFT | RunPod 48 GB GPU (L40S/RTX 6000 Ada/A6000) preferred for headroom; 32 GB RTX 5090 after smoke test; 24 GB only after measured fit at selected sequence lengths |
| Qwen3.8-27B teacher inference | RunPod 80 GB A100/H100 for BF16 candidate; 48 GB for permitted quantized inference after quality/throughput check; use identical teacher precision in comparison arms |

Unsloth reports roughly 10 GB/22 GB for Qwen3.5-4B/9B BF16 LoRA in its guide; actual peak depends on sequence length, batch, optimizer and implementation. Do not use generic QLoRA minima as guaranteed model-specific fit. Start a representative token-length smoke test (include long legal scenarios), verify peak VRAM, throughput, loss masking, checkpoint/resume, inference and export; select hardware and sequence cap from measured data. Do not silently truncate decisive facts or reasoning. For BF16 teacher, 27B weights alone are about 54 GB before KV cache/runtime overhead.

Use [RunPod Pods](https://www.runpod.io/pricing), not serverless as the default for training. Prefer Secure Cloud and an approved region for restricted data (EU if required); confirm provider/data-processing terms and sovereignty/security requirements before upload. For public/synthetic qualified data, Community Cloud may be considered by explicit owner decision. Use a pinned container/environment, persistent volume or approved durable artifact storage, access-controlled SSH/API credentials, no secrets in Git, checkpoints and verified downloads. Seal benchmark targets and restricted source materials away from generation/training workers. Stop/terminate idle pods only after verifying persistence/download; delete unneeded volumes per retention policy. Record GPU rate, active time, storage and transfer charges separately. RunPod pricing is dynamic; obtain live quotes and approve a capped budget before T4 teacher inference or T6 training. Extrapolate from measured tokens/sec and total processed tokens per arm, not example count alone. No cloud account setup or spending is authorized by the plan itself.

References checked 4 December 2026: [Unsloth Qwen3.5 guide](https://unsloth.ai/docs/models/qwen3.5/fine-tune), [Unsloth requirements](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements), [Unsloth Qwen3.8-27B inference guide](https://unsloth.ai/models/qwen3.8-27b), [RunPod GPU models](https://www.runpod.io/gpu-models). Recheck exact software/model revisions, availability and pricing at execution.

**T1 compatibility and cost check, 4 December 2026.** T1 recorded the revisions and Apache-2.0 declarations for all three Qwen checkpoints. GPU memory use, throughput and end-to-end compatibility still require a RunPod smoke test. [Checkpoint pins](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/compute.json)

For a separately authorized smoke test, pin the Secure Cloud region, image digest, GPU/driver, CUDA/PyTorch, Unsloth, Transformers, PEFT, TRL and tokenizer/template together in an isolated environment. Start with Qwen3.5-4B on 24 GB or Qwen3.5-9B on 48 GB for BF16 LoRA. The guide's approximate footprints are 10 and 22 GB respectively. Size the Qwen3.8-27B BF16 inference candidate on 80 GB. Test representative long French inputs, target masking, peak allocation, speed, inference and checkpoint/resume before estimating full runs. [Unsloth model guide](https://unsloth.ai/docs/models/qwen3.5/fine-tune) · [Teacher card](https://huggingface.co/Qwen/Qwen3.8-27B)

RunPod's displayed Pod rates on inspection were **$1.09/h for L40S 48 GB and $2.09/h for A100 PCIe 80 GB**. Illustratively, two hours on each costs $6.36 in GPU time. A 100 GB network volume retained for a month adds $7 at the listed sub-1-TB rate, before other disks, applicable transfer and taxes. Obtain a dated regional quote and owner-approved total cap first. Budget per arm from measured processed tokens divided by tokens/sec, add setup, evaluation, checkpoint and storage time, set a wall-clock stop, verify downloaded checkpoints, terminate the Pod and release the volume. Actual T1 GPU hours and external spend were zero. [Pod rates](https://www.runpod.io/pricing) · [Storage billing](https://docs.runpod.io/pods/pricing)

### 5.1 Dataset ablation

| Arm | Knowledge component | Reasoning component |
| --- | --- | --- |
| E0 | None | Unmodified student |
| E1 | Conventional teacher QA | None |
| E2 | KF-guided knowledge QA | None |
| E3 | Same KF-guided knowledge QA | Conventional teacher reasoning, same underlying evidence as E4, without structured model |
| E4 | Same KF-guided knowledge QA | Integrated KF/RF-guided reasoning |
| E5 | Same KF-guided knowledge QA | KF/RF reasoning plus correction/verification tasks |

Primary contrast: **E4 vs E3**. Match checkpoint, population of model inputs, source evidence (including relevant facts/rules in unstructured form for E3), teacher, generation/review policy, training token budget, knowledge/retention mixture, optimizer and inference budget. Freeze the task inventory before generation; report differences in filtering, accepted data, costs and coverage. E2 vs E1 tests structured knowledge supervision under matched conditions. E3 vs E2 and E5 vs E4 are secondary mixture comparisons unless additional matched controls isolate the added task types (including conventional correction for E5). Use E0 and the primary pair first; activate other arms subject to budget. If no matched baseline is possible, label the result exploratory rather than causal.

### 5.2 Independent evaluation

Freeze benchmark and split manifest before training or teacher target generation. Assign base scenarios, variants, paraphrases, correction pairs and derived rows to one split group; check near duplicates across splits. Hold out task combinations and scenario templates and, where feasible, entire rule/source families or editions. Shared statutes may be necessary in a narrow domain; document overlap explicitly and test reasoning on unseen compositions and fictional counterfactual rules with supplied evidence. No evaluation answers or reserved KYC/BE groups in training, teacher model inputs, selection or tuning. Keep test scenarios separate from development validation.

Evaluate the same checkpoints under three conditions: closed book (learned knowledge + reasoning), open book with identical evidence and no tools (primary reasoning measure), augmented with RF/RAG only as a separate optional system comparison. Measure conclusion correctness, intermediate checkpoints, legal applicability, exceptions, dates, calculations, uncertainty/abstention, verification/correction, counterfactual generalization, citation fidelity and general capability retention. Score documentary tasks against independently reviewed source-backed references and supported deterministic checks. Legal interpretations require expert-reviewed references. Report by difficulty, problem and group, with paired/group-aware confidence intervals and repeated seeds where feasible. Predefine primary metric and a practical effect threshold after baseline/power analysis, before viewing trained results. A null result is a valid research outcome.

## 6. Stage specifications and deliverables

### T1 — Scope, sources and shared contracts

**Model:** GPT-6.2 Astra / High.

Verify the active `dsly-tax-law-training` branch, HEAD, merged `main` baseline, B7 evidence, applicable AGENTS.md, actual schema/validators, source adapters and Contributors behavior. Confirm five-topic coverage, jurisdiction/date scope, expert/review path and source discovery strategy. Start with a bounded vertical slice but plan coverage of all admitted topics. Document the proposed Unsloth environment on RunPod and the controls for GPU and storage costs. Acquire a bounded authoritative source inventory under permitted access; log editions, gaps and rights. Implement only necessary native-source support and backward-compatible difficulty/typology changes. Register Droit fiscal in Contributors and verify selection/display; establish the integration path for subsequent real records. Do not alter historical records or force a separate KF pipeline.

**Deliverables:** source/scope manifest, candidate typology seed, rights matrix, minimal schema/UI or adapter changes and targeted regression evidence; RunPod compatibility and cost assessment; proposed T2 scope/budget. **Gate:** existing behavior preserved; original passages reproducibly resolvable; no unknown rights treated as permission; clear source coverage, Droit fiscal visible/selectable in Contributors, and bounded next task. Engineering may proceed on permitted records while training rights remain unresolved.

### T2 — Integrated domain knowledge and reasoning task discovery

**Model:** GPT-6.2 Astra / High.

Use Codex with authorized originals and professional typology to build the source-backed vocabulary, typed relations, legal rules, premises/conclusions, conditions/exceptions, constraints and knowledge dependencies. Capture authority, interpretation, ambiguities and missing texts. Discover tasks and verification feasibility from those assets, not historical scenarios. Pin the reviewed model and generation scope; reuse or refine shared concepts only with evidence.

**Expanded T2 scope and proposed launch budget.** Build on the accepted baseline in a new run. Cover all five topics with distinct documentary operations such as selecting a dated edition, tracing a statutory cross-reference, distinguishing actors or dates, and identifying missing evidence. Aim for 40–60 reviewed tasks in total, with an indicative average of 8–12 per topic. Use the actual distribution supported by the sources. The launch covers one discovery session, one independent source-review pass on included quota and up to four additional dated official editions. Budget zero expert hours, paid calls, GPU hours and external spend. Return the reviewed subset and the remaining gaps when the budget is exhausted.

Use controlled Contributors intake and isolate allowlisted inputs from historical scenarios and reserved groups. Freeze the independent reviewer's source findings before disclosing the candidate. Bind decisions to exact versions. For each topic record the operations, sources, knowledge, prospective difficulty, exclusions and distinct task count. Check source and provider rights for training early and record unresolved dependencies for T5. Keep tax-application tasks requiring professional judgment in a queue marked **pending expert review**. Any proposed answer stays with the review material. Exclude these tasks from admitted counts, training and scored evaluation until the required expert decision and applicable qualification checks are complete.

**Deliverables:** rf-2 sources/passages/vocabulary/knowledge/model/tasks, coverage matrix, scope exclusions and review decisions; per-topic task, difficulty and operation coverage and proposed scenario/benchmark counts, review capacity and generation budget. **Gate:** independent source/semantic review of admitted generation scope; valid model pins and no unsupported rules admitted. Expert approval where legal interpretation requires it; unresolved material may be excluded without blocking unrelated scope.

### T3 — Scenarios, references and independent benchmark

**Model:** GPT-6.2 Astra / High.

Allocate distinct training, development and sealed evaluation groups before deriving variants. Budget against the Section 4 training and evaluation scenario targets. Generate new realistic synthetic scenarios across the admitted topics, with decisive variants, missing facts, exceptions and temporal boundaries. Integrate actual authorized scenarios into Contributors per Section 3.4; test filtering by level and mixed-family metadata. Assign family/topic/category/problem, level and complexity. Record each scenario’s lineage and split group. Author separate references with evidence, intermediate checkpoints, alternative acceptable conclusions and missing facts. Have a separate reviewer solve from permitted facts/originals before seeing references; require domain expertise for legal correctness. Establish and freeze a sealed independent benchmark before teacher generation; keep benchmark inputs/references and review materials outside training worker allowlists.

**Deliverables:** versioned scenarios, references, reviews, lineage/split/coverage manifests, Contributors UI integration evidence and independent benchmark with scoring rubric. **Gate:** admitted scenarios and references checked, no answer leakage, group isolation demonstrated, evaluation reservations immutable, authorized Tax Law scenarios browsable in Contributors with expected filters and legacy regressions passing. Keep unresolved scenarios out of qualified use.

### T4 — Reasoning trajectories and verification

**Model:** GPT-6.2 Astra / High.

Run a permitted Qwen teacher (or explicitly permitted expert author) on isolated training inputs. Before RunPod use, confirm exact model precision/backend, rights, approved region and capped compute budget; measure representative throughput and peak memory before scaling. Generate observable solution steps, evidence/fact bindings, final answers and candidate corrections. Produce matched conventional and structured-evidence arms using Section 5. Verify quotations, chronology, arithmetic and dependency consistency; extend small executable checks only when declared semantics and independent positive/negative/boundary tests support them. Record actual tool observations and unsupported outcomes. Separate teacher candidates from independent legal review; do not let an author approve its own answer. Expose actual trajectories and judgments to authorized Contributors reviewers with regression and access-control tests.

**Deliverables:** teacher runner/config, trajectories, judgments, corrections, per-arm manifests, verification capabilities/tests, reviewer dispositions, Contributors trace/judgment visibility evidence and usage/cost. **Gate:** replayable inputs, documented permissions, isolation, valid provenance and reliable supported checks; unsupported legal claims remain pending expert review, not positive labels. Authorized reviewers can inspect the integrated Tax Law trajectories and judgments without exposing sealed evaluation material.

### T5 — Training-data qualification and export

**Model:** GPT-6.2 Sol / High. **Independent release reviewer:** GPT-6.2 Astra / High.

Record counts by topic, task, scenario and qualified training example in each training release. Build minimal reusable transformations for D1–D4 and optional D5/D6. Integrate with versioned Foundry records and Contributors review/release workflow where necessary; preserve demo/production distinctions. Display training eligibility and release dispositions explicitly in Contributors. Implement externally qualified training-release validation to replace the current unconditional training refusal only for eligible records. Require source/provider rights across the full dependency closure, authorized production decisions on exact versions, independent source review, expert decisions on legal interpretations and applicable verifier checks. Do not remove the existing safeguard without implementing its replacement. Check duplicates, splits, stale dependencies, permissions and exact row provenance. Keep negative examples correctly labelled. A valid demo release may coexist with a blocked training release.

**Deliverables:** model-independent canonical data, versioned Qwen-compatible SFT export, benchmark export separately, per-arm row manifests, optional preference/reward exports, eligibility report, Contributors release/eligibility visibility and authorization tests. **Gate:** independent release audit covers rights, expert decisions, data integrity, split isolation and regressions; authorized release actor approves training use. Zero eligible rows is an acceptable blocked result, not a reason to fill with provisional data. T6 cannot train until a nonempty qualified release and appropriate benchmark exist.

### T6 — Qwen post-training and independent evaluation

**Model:** GPT-6.2 Astra / High.

Confirm exact checkpoint, Unsloth stack, RunPod Pod, approved region and capped budget (Section 5.0). For the first Unsloth run on RunPod, pin a small subset of the T5 training release covering several topics, tasks and model input lengths. About 40 qualified training examples is an illustrative size. Use training-group examples only. Check template and loss mask, run training, save and reload the adapter, run inference, and record peak memory and throughput. Use the full eligible comparison datasets and sealed evaluation scenarios for the subsequent comparative run. Default to BF16 LoRA for Qwen3.5. Keep all comparison arms on the same training precision and matched inference settings; document any approved deviation. Freeze the experimental protocol and evaluate E0. Train E3 and E4 from the identical checkpoint and comparable settings; run remaining arms as justified. Use teacher-generated verified explanations through SFT (off-policy sequence distillation). Run held-out evaluation in closed/open-book modes, compare retained capabilities, record uncertainty, cost and failure analysis; optionally evaluate augmented system separately.

**Deliverables:** reproducible training configs, dataset/checkpoint pins, adapters or trained checkpoints, logs/costs, per-arm benchmark results and a research decision report. **Gate:** reproducible, leakage-controlled runs with documented comparisons and independently scored results. Do not require improvement to accept sound experimentation; distinguish experimental validity from evidence supporting the hypothesis. No deployment/publication. Recommend scaling, DPO/RL/OPD, or methodological revision only on evidence and separate owner authorization.

## 7. Operating protocol, acceptance and adaptive handoff

- The **Model:** field specifies the recommended Codex model and reasoning effort for the assigned stage, not a mandatory dependency. Use High by default as specified; reserve Extra High for difficult legal interpretations, architectural decisions or unresolved verification failures. Adjust for availability and task complexity, and record the actual model, effort and any deviation (or `unverified` if unknown). These settings apply to the engineering/review agent, not the Qwen teacher or student in Section 5. Separate author and reviewer sessions and retain their access boundaries; agent review does not replace required human legal expertise.
- Run one assigned primary stage per Codex session, with bounded repair or continuation only when necessary. Use the existing B1–B7 isolation, review, versioning and contribution controls; inspect actual code and local evidence rather than trust prior model reports. No automatic progression or new budget from an accepted gate.
- Close routine engineering gates using concrete tests and artifacts in the same session. Use independent review for admitted source interpretations, scenario and reference correctness and final training release; expert legal decisions and owner permissions cannot be self-certified. Do not require separate owner review for every successful engineering step. Reserve `pending_review` for a named outstanding mandatory decision. Minor nonblocking improvements become follow-ups.
- A blocker must identify the failed criterion, exact affected record/version, evidence and consequence. Exclude defective records/dependents if remaining scope is valid. Repair material findings together; retest changed paths and affected controls, preserving verified evidence for unchanged dependencies. Reopen settled findings only on new evidence.
- Record every run under a new versioned path (proposed `artifacts/reasoning-foundry/tax-law/<run-id>/`); preserve immutable manifests with code revision, hashes, model/effort if known, prompts, permissions, actual usage and checks. Keep large artifacts/local sensitive data out of Git as appropriate. No fabricated evidence or success claims. Document skipped checks and why.
- Each session updates Section 0 (status, gate, evidence, blockers), appends Section 8, and replaces the single active handoff, including a **Model:** recommendation for the next session (implementation, review or repair). If accepted, generate the next prompt from actual evidence and the next stage; if blocked, specify the missing prerequisite or bounded repair. Do not maintain a static prompt for every stage. Only the owner may approve material scope, budget, architecture or gate changes; record the decision before applying it.
- End each Codex reply with the gate result, owner next action, and exact copyable prompt from Section 0 naming the plan, stage, scope, accepted inputs, budget, deliverables and stop condition. When T6 is complete, replace the handoff with the final research disposition and evidence links. No next-stage prompt unless a separately approved follow-on exists.

## 8. Execution and decision history (append only)

### 2026-12-04 — Plan proposed

- Established the implementation baseline on `main` at commit `0e29805`, following the merge of `dsly-add-reasoning-foundry`. Development will proceed on `dsly-tax-law-training`.
- Adopted an integrated, agent-driven KF/RF workflow using authoritative sources directly, without mandatory use of the `knowledge_engineering` pipeline.
- Introduced the **Droit fiscal** family, five initial topics, mixed-family scenarios, standardized difficulty levels and provisional dataset coverage targets.
- Required Contributors integration for Tax Law knowledge, scenarios, reasoning trajectories, verification judgments and expert contributions.
- Selected Qwen teacher and student models for domain specialization through post-training, with SFT as the initial method.
- Selected Unsloth and RunPod as the preferred training infrastructure, with BF16 LoRA as the initial training configuration.
- Defined six implementation stages (T1–T6), recommended Codex models and reasoning efforts, acceptance criteria and an adaptive handoff protocol.
- Preserved existing KYC/BO artifacts, evaluation reservations, provenance and training-eligibility restrictions.
- Exact scope, source rights, model checkpoints, dataset quantities, infrastructure configuration and budget remain subject to verification and approval at the relevant stages.
- No implementation or training performed. All stages remain `not_started`. Next action: execute T1.

### Session record template (copy for each completed/blocked session)

- Date / stage / session ID / role / model and effort (if known):
- Starting revision and authorized inputs/scope/budget:
- Work performed / changed files / output manifests and hashes:
- Checks and actual results / review decisions / scope exclusions:
- Usage and cost / limitations / blockers / follow-ups:
- Execution status / gate / permitted uses / owner decision if required:
- Consumed handoff / next action (active prompt maintained in Section 0):

<a id="t1-gate"></a>

### 2026-12-04 — T1 engineering gate accepted

- **Session and authority.** `20261204-scope-001`, interactive Codex engineering session, GPT-6 family. Exact model deployment and reasoning effort unverified. The owner sent the Section 0 T1 assignment. The supplied plan was the only untracked file at entry. Work stayed on the feature branch at the verified merge. [Consumed assignment](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/authorization.txt) · [Versioned manifest](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/manifest.json.xz) (SHA-256 `eac8b5acb0d31879c2e40688eb5670a291168191f6cbe232de40a0a7bb040726`)
- **Preservation.** Recomputed the B7 candidate hash, 35 review file hashes, 1,177 inventory record pins, six source hashes and their rights, and the original release hash. The 9 dossiers in `g-attribution` and 5 in `g-suivi` remain reserved. All 21 await human expertise. SFT, process and RLVR each contain zero bytes and zero rows. No changes were made to the B1–B7 plan, AML/CFT records or a persistent user store. [Baseline receipt](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/baseline.json)
- **Source and contract decisions.** Captured eight DILA XML originals and one BOFiP HTML original. A Légifrance article GET returned HTTP 403, so acquisition used the publisher's open archive. Native XML resolves a unique named element's descendant text, with LF-normalized half-open character offsets. BOFiP needed explicit UTF-8 to preserve accents. Earlier HTML editions retain their original decoding rules. All nine sources and nine passages validate and replay locally. Fiscal scenarios, including mixed families, require a valid level. Legacy records can omit it, and `solver_input` still exposes only the public dossier. [Coverage and rights](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/scope-rights.json) · [Passage replay](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/check-passages.py)
- **Regression and interface.** All 115 targeted Foundry and Contributors tests passed, including every one of B7's 108 focused identities. Six new T1 tests and one post-B7 predecessor test account for the difference. Authenticated Chrome on a disposable SQLite database selected Droit fiscal, displayed 14 candidate typologies, zero fiscal scenarios and all 21 legacy scenarios at Non renseigné. The fictional parcel fixture matched both families at Moyen and returned zero at Facile. No browser errors were recorded. The full PostgreSQL/OCR suite was outside this targeted gate. [Test results](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/targeted-final.xml) · [Documentary browser](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/browser.json) · [Mixed-family fixture](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/scope/evidence/mixed-fixture.json)
- **Disposition.** `completed / accepted` for engineering scope and source discovery. Five topics have dated documentary anchors, with one domestic mère-fille slice first. Rights for specialist training, expert availability and resolution of dependencies remain open. No scenarios, model targets, training, publication, paid calls or cloud resources. External spend $0. Included-session tokens and internal provider cost were unmeasured. T2 remains unstarted pending owner authorization of the Section 3.5 caps. The single active prompt is in Section 0.

Replay the retained T1 manifest, baseline and source passages from the repository root. The gate wrapper mounts the two pinned Contributors runtime files for historical checks. The optional browser check writes into a fresh directory and accepts `--fixture` for the synthetic mixed-family run.

```sh
R=artifacts/reasoning-foundry/tax-law/20261207-expanded-001
GATE="$R/../20261207-terminology-baseline/with-gate-runtime.sh"
export PYTHONPATH=src:tests
"$GATE" .venv/bin/python -B "$R/replay-baseline.py" --scope
"$GATE" .venv/bin/python -B "$R/provenance/scope/check-browser.py" --output "$(mktemp -d)/browser"
.venv/bin/python -m pytest -p no:cacheprovider -q tests/reasoning_foundry tests/test_contributors_auth.py
```

<a id="t2-gate"></a>

### 2026-12-04 — T2 documentary gate accepted

**Decision.** `20261204-discovery-001` is `completed / accepted` for internal documentary engineering and review on `dsly-tax-law-training` at `0e2980597a892141a7e42eb2d66516d138f64a24`. The owner launched the capped T2 assignment and then chose documentary scope only. The final model is `mod-fiscal-documentaire@2`, canonical SHA-256 `da7d9814d6f2a0bd0c1be33ee853b1008bee352442425e50a65665bb8fab4fe8`. T2 manifest SHA-256 `9eb58ddf54e83982d88b1d50d612823e179b7ce21a4cf18ec9771b87beeca6db`. [Mandate](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/authorization.txt.xz) · [Manifest](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/manifest.json.xz)

| Check | Result and boundary |
| --- | --- |
| Source integrity and isolation | Replayed the T1 manifest, 36 evidence files, 11 implementation files and nine locators. A fresh reviewer read the nine originals before seeing the author's records. The author's discovery bundle contained only eight admitted XML editions and the 14 candidate tax typologies. The sandbox denied repository and network access. The two historical reserved groups were outside both data allowlists. [Isolation](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/isolation.json) · [Review protocol](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/protocol.json) |
| Controlled Contributors intake | Began with a private tax-only copy of the T1 metadata. The dated BOFiP URL remains proposal 9 awaiting a static publisher edition. Two discovery increments preserved the candidate history and linked the fiscal vocabulary to the final model. The final engineering release contains 8 sources, 14 passages, 14 typology entries, 12 vocabulary declarations, 9 knowledge items, 1 model and 5 opportunities. [Source admissions](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/intake/editions.json) · [Final release and pins](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/intake/terms/release.json) |
| Independent decisions | One source-review pass checked 69 exact versions, including six superseded versions. The initial VAT wording attached « chez le redevable » to the wrong event. The corrected term attaches it to exigibility. The reviewer supplied the exact decisions and reasons recorded through the local reviewer role. No expert hours or human legal decisions were used. [Blind reading](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/first-reading.json) · [VAT correction](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/draft-finding.json) · [Decisions](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/review/decisions.json) |
| Replay and budget | Verified the 63 active catalog pins on a reopened copy, all 14 exact XML locators, the independent decisions, and the internal access boundary. All 115 targeted Foundry/Contributors tests passed. No T2 application-code change, new browser run or full PostgreSQL/OCR rerun. Used zero new editions, paid calls, GPU hours and external spend. No scenarios, training or publication. Exact model deployment, reasoning effort and internal provider usage were unverified or unmeasured. [Replay](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/verification.json) · [Tests](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/provenance/discovery/evidence/regression.log) |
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
| Coverage and rights | The five carried tasks and 37 new instructions reach the 40–60 target. Mère-fille has 11, charges 9, déficits 9, TVA 8 and procédures 5. The two LPF articles support fewer independent documentary operations. Source licence and attribution are recorded. Provider terms for Qwen training and downstream rights remain unqualified. [Task coverage](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/coverage.md) · [Rights](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/rights.md) |
| Verification and usage | The controlled request rebuilt the candidate on its allowlist. Reopening a disposable copy verified the release, decisions, XML locators, scope, access controls and expert queue. All 115 targeted regressions passed. The run used one discovery session, one independent source-review pass and zero additional editions, expert hours, paid calls, GPU hours or external spend. Exact model deployment, effort, tokens and internal cost were unverified or unmeasured. [Replay checks](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/evidence/verification.json) · [Regression log](../artifacts/reasoning-foundry/tax-law/20261207-expanded-001/evidence/regression.log) |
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

**Decision.** `20261207-t3-001` is `completed / accepted` for internal documentary engineering and review. The feature branch remained at `0e2980597a892141a7e42eb2d66516d138f64a24`. The expanded T2 replay verified 155 active records, all 42 documentary tasks and the model hash. The owner launched the capped T3 assignment. Both authors and the independent reviewer used separate included Codex sessions. Exact deployment and reasoning effort were unverified. [Consumed assignment](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/authorization.txt) · [Baseline receipt](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/baseline.json) · [Access and review protocol](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/protocol.md)

| Gate evidence | Result |
| --- | --- |
| Split and pilot | Froze nine training families, five development families and nine evaluation families before derivation. The domestic mère-fille pilot cleared blind review on seven dossiers, source checks, worker isolation and authenticated Contributors access before expansion. [Frozen plan](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/split-freeze.json) · [Pilot decision and timing](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/pilot-gate.json) |
| Independent decisions | The reviewer solved from facts and dated DILA XML before receiving references. Initial review requested repairs to 3 pilot pins and 6 expansion pins. The release binds 64 accepted decisions to the final hashes. Six expert applications stay outside the release. [Pilot decisions](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/review/pilot/decisions.json) · [Expansion decisions](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/review/expansion/decisions.json) |
| Benchmark and coverage | Each of the 32 cases has a checked reference. Nine sealed cases in nine families have an independent scoring rubric and immutable hash reservations. LPF supplies three distinct families after overlap screening. The Section 4 minima still require 132 training-group cases and 141 evaluation cases. One or two evaluation groups per topic cannot support a topic-level comparison. [Coverage and power limits](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/coverage.md) · [Case lineage](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/split-manifest.json) · [Benchmark seal](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/benchmark/manifest.json) |
| Contributors and isolation | The ordinary catalog shows 23 nonsealed scenarios. The reviewer catalog also exposes their references. Both omit the evaluation dossiers and references from listings and direct reads. Chrome exercised the French taxonomy and level filters, scenario detail and reviewer navigation. The legacy 21-case and mixed-family checks passed, as did all 115 targeted regressions. The full PostgreSQL/OCR suite was outside this gate. [UI evidence](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/expansion-browse.json) · [Reviewer access](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/expansion-review.json) · [Split-only mounts](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/expansion-worker-views.json) |
| Budget and permitted uses | Recorded 0.526 engineering hours and 0.150 independent review hours using conservative elapsed-session estimates through packaging. External spend, paid calls, GPU hours, expert hours and new editions were zero. Provider tokens and internal cost were unmeasured. The run produced zero training examples, exports and model scores. T4 awaits authorization. [Usage](../artifacts/reasoning-foundry/tax-law/20261207-t3-001/evidence/usage.json) |

Run manifest SHA-256 `5831e17b28217365a179a9bda9ebed5c76ebd47b836b0102019735d85902c555`. The private Git-ignored T3 and T2 bundles must accompany another checkout. The single active assignment is in Section 0.

```sh
R=artifacts/reasoning-foundry/tax-law/20261207-t3-001
GATE="$R/../20261207-terminology-baseline/with-gate-runtime.sh"
PYTHONPATH=src "$GATE" .venv/bin/python -B "$R/verify.py"
```

<a id="t4-readiness"></a>

### 2026-12-07 — T4 readiness decision

**NO-GO for teacher generation.** The readiness assessment verified the accepted T3 and model pins, 18 training inputs across nine groups, and six case-listed original editions. Input lengths on the pinned Qwen template reached 36,765 tokens before arm instructions. The project still needs documented downstream rights for the Codex-derived material, a committed independent reviewer, an approved RunPod region and a dated quote with owner-approved limits. [Costed decision](../artifacts/reasoning-foundry/tax-law/20261207-t4-readiness-001/decision.md)

The proposed two-case, two-arm pilot requires 1.5 independent reviewer hours. Its two-hour compute and disk estimate is $4.22 before tax, with a proposed $6 all-in ceiling. Actual external spend, paid calls, GPU hours, expert hours and new editions were zero. Qualified examples remain at zero. T5 and T6 are unstarted. Private readiness manifest SHA-256 `f4fefaddf02d4b5964836cb0cab069eb91bf81e06831e35585c5b819cb9515a3`. [Versioned checks and configuration](../artifacts/reasoning-foundry/tax-law/20261207-t4-readiness-001/manifest.json)
