# Tax Law — Pilot 4 training plan

## Status

**29 December 2026.** The owner confirmed [rights and GPU spending](#rights-confirmation). Execution has not started.

| Stage | Execution | Status | Evidence or next action |
| --- | --- | --- | --- |
| T1 · Standalone migration | Local preparation and sealed migration | Ready | Import and verify the local and sealed inventories. |
| T2 · Explanation reconstruction | Local drafting and independent review | Pending | Rewrite and review 300 explanations. |
| T3 · Qualification and export | Local qualification | Pending | Qualify and reproduce the Trial D export. |
| T4 · Fine-tuning and validation | Local preparation → owner (RunPod) → offline evaluation | Pending | Train D, generate 75 answers and regrade all four models. |
| T5 · Sealed evaluation | Sealed preparation → owner (RunPod) → sealed evaluation | Pending | Generate 100 answers, regrade all four models and report results. |

## Next action

**[T1 · Standalone migration](#t1--standalone-migration)** — Start a fresh Codex session with **GPT-6.3 Astra, High reasoning** (Medium if High is unavailable). T1 runs locally without a GPU rental.

**Copyable prompt**

```text
Read doc/tax-law-pilot-4-training-plan.md. Execute T1 only under the repository LOOP workflow.
Apply the standing rights confirmation. Copy the training, validation and runtime inputs into a fresh dated T1 directory under artifacts/reasoning-foundry/tax-law-pilot-4/. Leave earlier pilots unchanged.
Delegate sealed test migration and verification to an independent evaluator agent. Request only the sealed inventory hash and verification summary.
Check the T1 gate using only Pilot 4 copies. Save the import manifests, checksums and verification evidence. Update Status with both inventory hashes and links to the summaries.
If T1 passes, replace Next action with a T2-only LOOP prompt and suggested settings. Otherwise record how to resume T1. Stop before rewriting any explanations.
```

At each handoff, update **Status** with evidence. Put the next copyable Codex LOOP prompt and suggested model and reasoning effort here, or provide the owner’s RunPod checklist and runbook. Advance only after the stage gate passes.

## Objective

Does a detailed, source-grounded explanation **before the conclusion** improve legal answers on the same cases used to evaluate Pilot 3?

| Model | Training | Pilot 4 inference |
| --- | --- | --- |
| Base | Unmodified Qwen3.5-9B | Reuse Pilot 3 answers |
| A | Pilot 2, original 300 cases | Reuse Pilot 3 answers |
| B | Pilot 3, same cases with two explanation steps after the conclusion | Reuse Pilot 3 answers |
| D | Same 300 cases with case-specific steps before the conclusion | Generate 175 answers |

The primary comparison, **D vs B**, tests decomposition and ordering together. Compare D with Base to assess fine-tuning and with A to measure the change from the original adapter. Exclude C because it used 600 training cases. The reused test set supports regression testing. Generalization to fresh cases remains unverified.

## Rights confirmation

**Owner confirmation, 29 December 2026.** The owner confirms the required rights for private internal use throughout Pilot 4, T1–T5. This covers copying admitted sources, cases, adapters and outputs, rewriting and independently reviewing explanations, qualification, export, fine-tuning, evaluation and internal research use.

The owner authorizes **uncapped private RunPod GPU rental** for the single Trial D run and its validation and test inference. Upload qualified D training and validation rows for T4. On a separate private T5 pod, send only test questions, facts, permitted excerpts and opaque IDs with the required model and runtime files. Return test outputs directly to the evaluator. Keep test references, mappings, historical answers and grading materials local under seal.

Apply this standing authorization across all five stages without repeated rights or rental approval within scope. Preserve licences, attribution, editions, URIs and provenance. Record the SHA-256 of this section at export. Revisit authorization only if the materials, terms or intended use exceed this scope.

## Dataset

Keep the 31 December 2024 reference date and all original split assignments. The five sujets are **Régime mère-fille**, **Déductibilité des charges**, **Déficits fiscaux**, **TVA — droit à déduction** and **Procédures fiscales**. Each has the same distribution.

| Split | Facile per sujet | Moyen per sujet | Difficile per sujet | Per sujet | All five sujets |
| --- | ---: | ---: | ---: | ---: | ---: |
| Training | 18 | 30 | 12 | 60 | 300 |
| Validation | 3 | 7 | 5 | 15 | 75 |
| Test | 4 | 10 | 6 | 20 | 100 |
| **Total** | **25** | **47** | **23** | **95** | **475** |

Each sujet has 48 original training cases and 12 variants. Across the 240 training families, **60 of 300 rows (20%)** change one decisive fact. Keep each variant with its original and preserve the changed fact when rewriting the explanation. Validation and test each use one case per family. No family crosses splits. No new cases are needed.

## T1 · Standalone migration

Use fresh private directories under `artifacts/reasoning-foundry/tax-law-pilot-4/YYYYMMDD-tN-stage-001/` following the [artifact policy](../artifacts/README.md). Preserve earlier pilots unchanged. Copy files independently, without links to prior runs.

| Destination | Import once |
| --- | --- |
| Training | [Pilot 2 qualified training packet and JSONL](../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/README.md). Verify all 300 prompts against [Trial B](../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/train-b.jsonl) in original order. |
| Validation | [Pilot 3 validation packet and JSONL](../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/README.md) and 225 Base, A and B answers from the [validation return](../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-validation-001/results/SHA256SUMS). |
| Evaluator only | [Sealed test split](../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/evaluator-summary.json), references, prompt order, ID mappings and 300 Base, A and B answers from the [sealed return](../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-return-001/sealed-evaluation/results/SHA256SUMS). Keep these in `sealed-evaluation/`. |
| Runtime | [Comparison settings and checkpoint locations](../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/pins.json), A and B weights and configurations, tokenizer, chat template, dependency lock, [training and inference tools](../scripts/gpu-training/tax-law-pilot-3/) and [run record template](../scripts/gpu-training/run-details-example.txt). |

Copy the associated source editions, attribution, rights, review evidence and split manifests into the appropriate workspace. Include the tools needed to reproduce qualification, export and blind grading. Exclude C outputs and prior grades from review packets. Record the original path, Pilot 4 relative path and SHA-256 for each copy. Verify one answer per comparator per case against prompt, model and settings hashes.

**T1 gate.** Both inventories verify independently using only Pilot 4 paths. All 475 cases match the frozen splits and quotas, and all 525 historical answers match their prompts and model settings. From T2 onward, use this plan and the Pilot 4 copies. Historical paths serve only as provenance.

## T2 · Explanation reconstruction

Keep the question, facts, evidence, difficulty and supported conclusion fixed. Rewrite only the explanation in French. Use as many steps as the case requires, typically **3–8**. Give each step a unique `id`, a case-specific `action` and a checkable intermediate result in `output`. List only the `facts`, `passages` and earlier step IDs (`depends_on`) it actually uses. Use empty lists where appropriate.

This illustrative completion assumes a fictional rule that starts a ten-day period the day after receipt.

```text
Justification
[s1] Dater la réception — Le reçu porte la date du 4 juin. [F1]
[s2] Déterminer le délai — Les dix jours calendaires commencent le lendemain de la réception. [p-delai@1]
[s3] Calculer l’échéance — Le 5 juin est le premier jour et le 14 juin le dixième. [s1] [s2]
[s4] Comparer les dates — Le dépôt du 13 juin précède l’échéance du 14 juin. [F2] [s3]

Textes cités : [p-delai@1]

Conclusion
- Le dépôt a été effectué dans le délai.
```

An independent reviewer first solves the case from its prompt and evidence, then checks the exact proposed answer, steps, dependencies, calculations and limits. Check that the changed fact in each variant is handled correctly. Correct and rereview rejected versions. Resolve any conflict with the original conclusion before export. Keep validation and test materials out of drafting. Independent AI review suffices for this research pilot. Record any expert review separately.

**T2 gate.** Independent reviewers have accepted the exact versions of all 300 explanations, including the 60 variants. Original inputs and supported conclusions are unchanged. No review disputes remain.

## T3 · Qualification and export

Export one JSON object per line in `train-d.jsonl`. Preserve the original `prompt` array with its single user message. Write one assistant message in `completion`. In `completion[0].content`, place `Justification` with ordered, cited steps first, then any applicable `Constats`, `Éléments manquants` or `Options`, then `Textes cités`, and **`Conclusion` last**. Keep the imported validation and test references unchanged.

Verify that citations and dependencies resolve, prompts are unique and families stay within splits. Render with the pinned template and thinking disabled. Mask the prompt and supervise the complete answer and end token. Check that every training and validation row fits 4,096 tokens without truncation.

**T3 gate.** Before rental, reproduce all 300 accepted rows byte for byte. All checks must pass with no unresolved holds. Freeze the manifest with the accepted versions, rights evidence and export hashes.

## T4 · Fine-tuning and validation

**Local preparation.** Adapt the local tools for D only. Update filenames, counts and hashes. Package `train-d.jsonl`, `validation.jsonl`, runtime files, scripts and checksums. Keep historical answers, A and B adapters and review records local. Verify the package and runbook, hand them to the owner and stop before rental.

| Setting | Fixed value |
| --- | --- |
| Base | `Qwen/Qwen3.5-9B` at `c202236235762e1c871ad0ccb60c8ee5ba337b9a` |
| Runtime | One A40 48 GB, Python 3.12, T1 dependency lock, BF16, SDPA, gradient checkpointing, no packing |
| Fresh LoRA | Rank 16, alpha 16, dropout 0, no bias. Target attention q/k/v/o and MLP gate/up/down projections. |
| Optimizer | AdamW, constant `1e-4`, zero weight decay, gradient norm cap 1, loss weighted by supervised tokens |
| Schedule | Seed 3407, shuffle with seed + epoch, microbatch 1, accumulation 2, two epochs of 150 updates each (300 total) |
| Both inference splits | Greedy, one beam, repetition penalty 1, thinking off, left-padded batches of three in the imported order, 4,096 new tokens maximum within a 16,384-token context |

**Owner (RunPod).** Test the shortest and longest rows in a disposable smoke run. Verify finite loss, an adapter update, memory fit, reload and termination. Start D afresh and save both checkpoints. Use **epoch 2** for comparison. Generate only D’s 75 validation answers. Return checkpoints, logs, metrics, answers and checksums.

**Offline evaluation.** Verify the return, including answer IDs and prompt hashes. Independent reviewers regrade all four models using the [shared rubric](#shared-evaluation).

**T4 gate.** Verify 300 training updates, 75 new answers and 300 fresh blind grades. Freeze the epoch-2 adapter hash, inference settings and validation results. Stop before preparing test inference.

## T5 · Sealed evaluation

**Sealed preparation.** The evaluator verifies the T4 freeze and 100 test prompts, prepares the prompt-only package with opaque IDs and hands off a separate inference runbook to the owner. Stop before rental.

**Owner (RunPod).** On a separate private pod, generate only D’s 100 answers under the frozen T4 settings. Return outputs, logs and checksums directly to the evaluator.

**Sealed evaluation.** The evaluator verifies the return against the frozen prompts and settings. Independent reviewers regrade all four models under seal using the [shared rubric](#shared-evaluation).

**T5 gate.** Verify 100 new answers and 400 fresh blind grades. Publish only aggregate paired results and a recommendation in this plan. Keep case-level evidence sealed and close the pilot.

## Rental records

For each rental, verify the input checksums before execution and the returned archive and extracted files locally. Terminate the pod and remove remote storage. Use the T1 template to record configuration, hashes, elapsed time, interruptions, cleanup and actual cost in a separate `run-details.txt` alongside each return.

## Shared evaluation

For each case, independently shuffle the four answers and hide model identities and previous grades. Grade all **700 answers** afresh against the same references, including capped responses as returned. Freeze each split’s grades before revealing model identities.

Award one point each for a supported conclusion, application to decisive facts, faithful citation of the applicable source and correct handling of missing evidence or limits. Count an answer once as critical if it contains any unsupported tax conclusion or cites a source that contradicts the answer. A full pass requires 4/4 and no critical error. Step count and answer order earn no points.

Report validation and test separately. Use the **mean test score out of four** as the primary outcome. For D minus each comparator, resample matched cases within each sujet 20,000 times (seed 20261228). Report the observed mean paired difference and a 95% interval using the 2.5th and 97.5th percentiles of the resampled means. Treat a D–B interval including zero as inconclusive. Report full passes, critical answers and the four criterion counts. Highlight any increase in critical errors. Record the review method and limitations, including visible answer style and the single training run.
