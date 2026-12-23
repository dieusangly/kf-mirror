# Tax Law — Pilot 3 training plan

## Status

| Stage | Execution | Status | Evidence or next action |
| --- | --- | --- | --- |
| T1 · Initialization and sources | Local preparation | Next action | Import Pilot 2 assets and establish fresh case opportunities. |
| T2 · Cases and review | Local drafting and review | Pending | Enrich 300 existing cases and prepare 475 new release cases, with 100 reserve briefs. |
| T3 · Qualification and export | Local qualification | Pending | Freeze and verify 300 Trial B rows, 600 Trial C rows, 75 validation rows and 100 sealed test rows. |
| T4 · Fine-tuning and validation | Local preparation → owner (RunPod) → offline evaluation | Pending | Prepare the package, train and generate validation answers, then grade and freeze the adapters. |
| T5 · Sealed evaluation | Sealed preparation → owner (RunPod) → sealed evaluation | Pending | Prepare sealed prompts, generate test answers, then blind-grade and report results. |

## Next action

**T1 · Initialization and sources** — Start a fresh Codex session with **GPT-6.3 Astra, High reasoning** (Medium if High is unavailable).

**Copyable prompt**

```text
Read doc/tax-law-pilot-3-training-plan.md. Execute T1 only under the repository LOOP workflow.
Import and verify the required Pilot 2 assets into the Pilot 3 artifact root. Establish the dated source register and coverage matrices for all five sujets, including release and reserve quotas. Keep sealed material under the evaluator's access controls and apply the standing rights authorization already recorded in the plan.
Save the import manifest, source registers, coverage matrices, gap notes and verification evidence in a dated T1 directory under artifacts/reasoning-foundry/tax-law-pilot-3/.
Update Status with the T1 evidence. If the gate passes, replace Next action with the copyable prompt and suggested model and reasoning effort for T2. Stop before drafting cases.
```

At each handoff, update Status and replace Next action with the next Codex prompt and suggested settings or the owner's RunPod checklist and runbook. Keep suggested settings in this section only.

## Objective

Measure whether richer legal explanations and additional training cases improve the local Qwen3.5-9B tax law model. [Pilot 2 results](tax-law-pilot-2-training-plan.md#sealed-test-results)

| Model | Training data | Purpose |
| --- | --- | --- |
| Base | Unmodified pinned checkpoint | Reference |
| Trial A | Pilot 2 selected adapter, trained on 300 original cases | Existing fine-tuning reference |
| Trial B | Same 300 cases with richer reviewed explanations | Measure the effect of improved explanations |
| Trial C | Trial B's 300 rows plus 300 new cases with rich explanations | Measure the effect of additional data |

## Dataset targets

Retain the five sujets and difficulty allocations from [Pilot 2](tax-law-pilot-2-training-plan.md#case-targets).

| Sujet | Trial B train | New train | Trial C train | Fresh validation | Fresh test | New reserves |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Régime mère-fille | 60 | 60 | 120 | 15 | 20 | 20 |
| Déductibilité des charges | 60 | 60 | 120 | 15 | 20 | 20 |
| Déficits fiscaux | 60 | 60 | 120 | 15 | 20 | 20 |
| TVA — droit à déduction | 60 | 60 | 120 | 15 | 20 | 20 |
| Procédures fiscales | 60 | 60 | 120 | 15 | 20 | 20 |
| **Total** | **300** | **300** | **600** | **75** | **100** | **100** |

For each sujet, use the following exact difficulty quotas and reserve allocation, verified against the [Pilot 2 T2 quota checks](../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t2-briefs-001/checks.json).

| Split per sujet | Facile | Moyen | Difficile | Reserve (F/M/D) |
| --- | ---: | ---: | ---: | --- |
| Trial B · imported train | 18 | 30 | 12 | — |
| New train | 18 | 30 | 12 | 4 / 6 / 2 |
| Trial C · combined train | 36 | 60 | 24 | 4 / 6 / 2 (shared with new train) |
| Fresh validation | 3 | 7 | 5 | 1 / 1 / 1 |
| Fresh test | 4 | 10 | 6 | 1 / 2 / 2 |

The release contains 775 unique cases. Prepare 475 new release briefs and 100 reserve briefs (60 train, 15 validation, 25 sealed test). Keep each reserve in its assigned sujet, split and difficulty. Trial C shares the new training reserves. Preserve Trial B's original case set for comparison with Trial A.

## Rights confirmation

**Owner clarification, 23 December 2026.** Pilot 3 proceeds under the standing rights conditions established for Pilot 2, extended to the full Pilot 3 workflow. The GPU rental budget is uncapped. Authorization covers:

- Reuse and enrichment of Pilot 2 assets, and preparation, independent review and export of new cases from admitted sources.
- Private internal fine-tuning, evaluation and use of the resulting adapters.
- Private RunPod GPU rentals and upload of qualified training and validation rows for training, validation scoring and inference.
- Separate private sealed-test inference using only questions, facts, permitted evidence and opaque IDs. Retain reference answers, grading materials, ID mappings and reserves in the sealed evaluator.

Apply this standing authorization throughout T1–T5 and record its hash at export. Preserve source licences, publisher attribution, applicable editions and provenance. Admit only sources and uses covered by the authorization. Replace unsuitable candidates with cleared alternatives. [Pilot 2 rights precedent](tax-law-pilot-2-training-plan.md#rights-confirmation)

## T1 · Initialization and sources

Store every Pilot 3 run in `artifacts/reasoning-foundry/tax-law-pilot-3/YYYYMMDD-tN-stage-001/`. Follow the existing private artifact policy, using separate sealed evaluation directories. [Artifact policy](../artifacts/README.md)

- Copy the 300 qualified Pilot 2 training records and prompts, review decisions, supporting source editions, licences, provenance, selected Trial A adapter, model and runtime pins, and aggregate results needed for comparison. Record origin paths and verify hashes in a Pilot 3 import manifest. Use these independent copies for all subsequent work.
- Keep Pilot 2 sealed content under seal. Have the evaluator check fresh case families against the prior splits and reserves and record the leakage check in Pilot 3. Preserve the metadata needed to replay this check under the same access controls.
- Keep the 31 December 2024 reference date and verify the edition applicable to each case's facts. Expand the official sources as needed to support at least 115 fresh case opportunities per sujet (95 release and 20 reserve). Preserve Pilot 2's difficulty definitions and prioritize decisive facts, exceptions and calculations, especially in TVA and déductibilité des charges.
- Assign families to splits before drafting. Aim for 20% controlled variants among the 300 new training cases, changing one decisive fact per variant. Keep related cases together and use independent base families for validation and test.

**Gate:** Verified local imports and sufficient rights-cleared, dated source coverage for every quota, including reserves.

## T2 · Cases and review

1. Enrich the explanations for all 300 imported training cases. Preserve their original questions, facts, permitted evidence, difficulty and supported conclusions. Connect each decisive legal condition and exact source to the facts, apply any exception or calculation, and explain the conclusion and limits. Match explanation depth to case complexity.
2. Draft the new release and reserve briefs across all 45 quota cells. Produce source-backed release cases, applying the same explanation approach to the 300 new training cases. Keep test cases and test reserves sealed.
3. Independently review each release case and exact answer/explanation version. Correct and rereview rejected versions. Replace unsuitable new cases from the matching reserve quota, including dependent variants if their base case is rejected. Replenish cleared reserves as needed.

**Gate:** All 300 original cases with enriched, independently accepted explanations, and 475 new independently accepted cases meeting every quota.

## T3 · Qualification and export

Qualify exact reviewed versions in batches. For failed qualifications, return to T2 for correction or reserve replacement. Count a case toward its quota once both review and qualification pass.

Freeze a shared manifest, split/family metadata, rights and review evidence, coverage, eligibility ledger and file hashes. Export using Pilot 2's conversational Qwen format and tokenizer/template pins. Confirm full answers and end tokens, masked labels, and runtime length fit without truncation. [Pilot 2 export procedure](tax-law-pilot-2-training-plan.md#t4-release-checks)

| File | Rows | Access |
| --- | ---: | --- |
| `train-b.jsonl` | 300 | Qualified enriched Pilot 2 cases |
| `train-c.jsonl` | 600 | All Trial B rows byte-identical, plus 300 new cases |
| `validation.jsonl` | 75 | Fresh common validation set |
| `test.jsonl` | 100 | Sealed evaluator only |

**Gate:** All target counts and difficulty quotas met, zero duplicates or cross-split family leakage, zero unresolved review or rights holds, and verified export hashes. Confirm Trial B's exact row inclusion in Trial C.

## T4 · Fine-tuning and validation

**Local preparation.** Reuse the [Pilot 2 runbook](../scripts/runpod-training/tax-law-pilot-2/README.md) to prepare a Pilot 3 package with the frozen datasets and pinned tools. Validate label masking and token limits locally and hand off the JupyterLab checklist and commands to the owner.

**Owner (RunPod).** Deploy a private pod and smoke-test the package on GPU.

- Train fresh BF16 LoRA adapters B and C from the same pinned `Qwen/Qwen3.5-9B` revision (`c202236235762e1c871ad0ccb60c8ee5ba337b9a`). Use Pilot 2's selected learning rate of `1e-4` and two epochs for both, with identical LoRA, optimizer, batch, seed and schedule settings. Record the different numbers of training tokens and updates resulting from the dataset sizes.
- Generate 300 validation answers (75 each for base, A, B and C) on identical inputs and decoding settings. Use the fixed epoch-2 adapters for the comparison.
- Download and verify checkpoints, logs, metrics, generated answers and hashes. Terminate the pod and record actual rental and storage charges, runtime, GPU and region.

**Offline evaluation.** Verify the downloaded results, blind-grade all validation answers, and freeze the compared adapters and inference settings.

Use the Pilot 2 rubric for validation and test. Award one point each for a supported conclusion, application to decisive facts, faithful citation of the applicable source, and correct handling of missing evidence or limits. Count unsupported tax conclusions or citations to sources that contradict the answer as critical errors. A full pass requires all four points and zero critical errors.

**Gate:** Both trainings completed, all validation answers and grades verified, and the compared adapter hashes and inference settings frozen before accessing sealed test inputs.

## T5 · Sealed evaluation

**Sealed preparation.** Verify the frozen adapters and prepare 100 prompt-only records with opaque IDs under seal. Hand off the verified transfer package and separate inference runbook to the owner.

**Owner (RunPod).** Deploy a separate private inference pod and upload only the sealed evaluator's prompt package. Return and verify 400 answers (100 per model), remove remote copies and terminate the rental.

**Sealed evaluation.** Blind-grade all four answers for each case. Obtain a second independent review of a sample and adjudicate disputed grades. Seek tax expert review of a sample and record its availability and findings.

Report overall and per-sujet paired scores, including A → B, B → C and base comparisons. Measure full passes, critical errors, the four rubric criteria, response length and inference time, with paired uncertainty estimates. Report reviewer agreement and the actual cost. Keep case-level evidence sealed and publish aggregate results in this plan.

**Gate:** Verified complete fresh benchmark evaluation and a recommendation based on legal reasoning improvements, critical errors and efficiency.
