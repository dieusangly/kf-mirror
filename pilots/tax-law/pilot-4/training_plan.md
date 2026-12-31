# Tax Law — Pilot 4 training plan

[All pilots](../../README.md#french-tax-law) · [GPU runbook](gpu_runbook.md) · [Approval record](#rights-confirmation)

## Status

[Inventory checksums for replay](#inventory-checksums-for-replay)

**Pilot 4 closed on 30 December 2026. All five gates passed.** D outscored B on the [100 reused test cases](#t5-test-results). The [75-case validation comparison](#validation-results) was inconclusive. The gates verify completeness and reproducibility. They do not establish deployment readiness.

**29 December 2026.** T1 passed under the [standing authorization](#rights-confirmation). The [Pilot 4 replay](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t1-migration-001/README.md) verified 475 cases in 415 families, all 45 quota cells, 300 training prompts in Trial B order and 525 historical answers. No family crosses splits.

| T1 inventory | Verification |
| --- | --- |
| Local | [300 training cases, 75 validation cases and 225 answers](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t1-migration-001/verification.json) |
| Sealed | [Evaluator summary for 100 test cases and 300 answers](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t1-migration-001/evaluator-summary.json) |

**T2 passed on 29 December 2026.** Three independent AI reviewers accepted [300 exact versions](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t2-explanations-001/accepted.jsonl) across 240 training families, including all 60 variants. All 37 initial rejections passed rereview. Inputs and conclusions are unchanged, with no open holds. [T2 inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t2-explanations-001/SHA256SUMS)

**T3 passed on 29 December 2026.** Replay reproduced all 300 accepted records and [Trial D rows](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t3-export-001/train-d.jsonl) byte for byte, preserving prompt order, answers and all 60 decisive changes. All 940 steps passed citation and dependency checks. The 375 unique local prompts passed masking and full answer plus end-token supervision with thinking off. Maximum lengths were 2,840 training and 2,763 validation tokens, with no truncation or holds. Test isolation relies on the T1 evaluator summary. [T3 inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t3-export-001/SHA256SUMS)

**T4 local preparation passed on 29 December 2026.** All three local inventory hashes matched. T3 replay passed without holds. [Local checks](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/checks.json) reproduced the 13-file D-only archive byte for byte and verified row order, token limits and masks for all 375 rows. Eight CPU tests passed, including a synthetic return. [T4 inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/SHA256SUMS)

**T4 training.** Trial D completed 300 updates on one A40. Both checkpoints passed verification. All 75 epoch-2 validation answers ended at the chat terminator. [Results inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-validation-001/results/SHA256SUMS)

**T4 evaluation.** [Offline verification](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/checks.json) matched one answer per model on all 75 prompt hashes. Three independent AI reviewers graded 25 cases each. All [300 fresh grades](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/blind-freeze.json) were frozen before identities were revealed. [Evaluation inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/SHA256SUMS)

**T5 sealed preparation.** The evaluator verified the T4 gate, D epoch-2 adapter, settings and sealed T1 inventory. All 100 unique prompts matched their opaque IDs, token hashes and original order. The 13-file D-only package rebuilt byte for byte and passed extraction checks. [Preparation inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-preparation-001/SHA256SUMS)

**T5 inference.** All 100 ordered D epoch-2 answers passed sealed verification with zero cap hits. See the [rental records](#rental-records) for return hashes and cleanup checks.

| Stage | Execution | Status | Evidence |
| --- | --- | --- | --- |
| T1 · Standalone migration | Local preparation and sealed migration | Passed | [Gate report](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t1-migration-001/gate.json) · [Local imports](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t1-migration-001/import-manifest.json) |
| T2 · Explanation reconstruction | Local drafting and independent review | Passed | [Gate](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t2-explanations-001/gate.json) · [Blind review record](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t2-explanations-001/review-record.json) · [Summary and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t2-explanations-001/README.md) |
| T3 · Qualification and export | Local qualification | Passed | [Gate](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t3-export-001/gate.json) · [Manifest](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t3-export-001/manifest.json) · [Read-only replay](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t3-export-001/README.md) |
| T4 · Fine-tuning and validation | Local preparation → owner (RunPod) → offline evaluation | Passed | [Gate](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/gate.json) · [Epoch-2 adapter and settings](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/pins.json) · [Paired results](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/aggregate.json) · [Run records](#rental-records) · [Training metrics](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-validation-001/results/training.json) · [Generation settings](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-validation-001/results/generation.json) |
| T5 · Sealed evaluation | Sealed preparation → owner (RunPod) → sealed evaluation | Passed | [Test results](#t5-test-results) · [T5 runbook](gpu_runbook.md#t5-sealed-inference) · [Preparation checks](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-preparation-001/checks.json) |

### Inventory checksums for replay

The frozen qualification and evaluation tools check these SHA-256 digests of the inventory files.

| Stage | Inventory SHA-256 |
| --- | --- |
| T1 local | `84b08cb2787a40e3203f5382b231bfa7c4c1379ae4597a590dbfdd2c86d8a3f5` |
| T1 sealed | `89fe396f940731f9b99023d39859af329dbf46008b594769f6ca50c2cdc2f510` |
| T2 explanations | `51fe24f06d06c6278aedc1118b7cddae81dc4b4d06ae85c549930f4fd96adcd8` |
| T3 export | `4718d9bcaa4b9670dbe06035fbd8c9735b198565301eccdb99a543f24af74d4c` |
| T4 training | `546c8c1484088d865e951e092eadeae0c7a9bedcf799f910e2ebb399da393568` |
| T4 evaluation | `d8c060ceda72e978bfed8b6faf2cce98f9500b8e3100ac1e38b9cfe02052f944` |
| T5 preparation | `33ef30ae38712af005b38ef79a554f548573680923b95874411e2a8e67684a12` |
| T5 evaluation | `74e0e72f05003f1955ededa93fb29bea6510628d824498b6cbb920f9168d2c04` |

The [T4 inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-preparation-001/SHA256SUMS) has SHA-256 `67e0c70f9f4c316a8d85dab25f4acda0249c6212cacfe5c5b5018b54558dfa0f`.

## Validation results

**D vs B was inconclusive.** D averaged 1.587/4 against B’s 1.547/4. The paired difference was +0.040 (95% interval −0.307 to +0.387). D had 18 full passes and 51 critical answers, compared with 16 and 53 for B. **D had two more critical answers than A** (51 vs 49). See the [validation report](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t4-evaluation-001/README.md) for all comparisons, criterion counts and limitations.

## T5 test results

On the 100 reused test cases, D averaged **2.79/4** against B’s **2.23/4**. The primary paired difference was **+0.56 points** (95% interval **+0.22 to +0.90**). D scored higher on 40 cases, tied on 43 and scored lower on 17. It earned 19 more full passes and had 27 fewer critical answers than B.

| Model | Mean / 4 | Full passes | Critical answers | Supported conclusion | Decisive facts | Faithful citation | Evidence or limits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 2.33 | 36 | 61 | 73 | 64 | 53 | 43 |
| A | 2.31 | 37 | 50 | 47 | 60 | 56 | 68 |
| B | 2.23 | 37 | 58 | 50 | 55 | 56 | 62 |
| D | 2.79 | 56 | 31 | 65 | 69 | 69 | 76 |

Counts are out of 100 answers per model. The [shared evaluation](#shared-evaluation) used 20,000 paired bootstrap resamples within the five sujets (seed 20261228). The intervals cover differences in mean score. Critical counts are descriptive.

| Paired test contrast | Mean difference / 4 | 95% interval | Change in full passes | Change in critical answers |
| --- | ---: | ---: | ---: | ---: |
| **D − B (primary)** | **+0.56** | **+0.22 to +0.90** | **+19** | **−27** |
| D − Base | +0.46 | +0.14 to +0.78 | +20 | −30 |
| D − A | +0.48 | +0.15 to +0.81 | +19 | −19 |

**Recommendation.** Advance D to independent expert review on fresh cases. D improved on B across all four criteria and had fewer critical answers than every comparator. Still, **31 of D’s 100 answers were critical**, and Base earned more supported conclusions (73 vs 65). These results do not support unsupervised deployment.

**Verification and review.** The sealed T1 inventory and extracted return verified against their recorded digests. The archive digest in the rental record matched the retained sidecar. The evaluator checked D’s epoch-2 adapter and settings against the T4 pins and matched one answer per model to each frozen ID and prompt hash. No answer hit the cap. Three independent AI reviewers in separate contexts graded 34, 33 and 33 complete cases with independently shuffled answers, hidden identities and no prior grades. The evaluator verified and froze all 400 fresh grades and rationales before opening the key. A second calculation reproduced the counts and paired intervals.

**Sealed replay.** The [evaluator instructions](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-evaluation-001/sealed-evaluation/README.md) reproduce the [aggregate results](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-evaluation-001/sealed-evaluation/aggregate.json) from the frozen grades. [T5 evaluation inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-evaluation-001/sealed-evaluation/SHA256SUMS)

**Limitations.** One reviewer graded each case, so reviewer agreement is unknown. Answer style could reveal identity. The intervals reflect case resampling only. A single training run and a reused test set leave run-to-run variation and generalization to fresh cases unresolved. D changed explanation detail and ordering together, so the comparison cannot isolate either effect.

### Structural compliance

**D usually opened with numbered reasoning. Fewer than half of its answers matched the full training format.** This supplementary check took place after blind grading and did not affect scores or gate decisions.

| Observed structure | Validation (75) | Test (100) |
| --- | ---: | ---: |
| D opens with numbered `Justification` steps | 75 (100%) | 98 (98%) |
| D opens with reasoning, then gives `Textes cités` and a final section | 75 (100%) | 97 (97%) |
| D ends with a section headed `Conclusion` | 36 (48%) | 47 (47%) |
| D ends with a section headed `Conclusion` or `Réponse` | 40 (53%) | 65 (65%) |
| D matches the full [T3 format](#t3--qualification-and-export) | 36 (48%) | 42 (42%) |
| B opens with `Conclusion` before numbered reasoning | 75 (100%) | 99 (99%) |

The full format required ordered steps with citation markers, any optional sections in the prescribed order, `Textes cités` and a final bulleted `Conclusion`. Other endings included amounts, limits and results under different headings. A different heading alone does not establish that the answer omitted a legal conclusion.

| Opening reasoning steps in D | None | 2 | 3 | 4 | 5 | 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Validation | 0 | 3 | 55 | 12 | 4 | 1 |
| Test | 2 | 5 | 80 | 9 | 4 | 0 |

Each numbered `Justification` section included at least one source passage marker. Some individual steps referred only to facts or earlier steps. The [blind legal review](#shared-evaluation) assessed whether the cited sources supported the claims.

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

Use fresh private directories under `artifacts/reasoning-foundry/tax-law-pilot-4/YYYYMMDD-tN-stage-001/` following the [artifact policy](../../../artifacts/README.md). Preserve earlier pilots unchanged. Copy files independently, without links to prior runs.

| Destination | Import once |
| --- | --- |
| Training | [Pilot 2 qualified training packet and JSONL](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/README.md). Verify all 300 prompts against [Trial B](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/train-b.jsonl) in original order. |
| Validation | [Pilot 3 validation packet and JSONL](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/README.md) and 225 Base, A and B answers from the [validation return](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-validation-001/results/SHA256SUMS). |
| Evaluator only | [Sealed test split](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/evaluator-summary.json), references, prompt order, ID mappings and 300 Base, A and B answers from the [sealed return](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-return-001/sealed-evaluation/results/SHA256SUMS). Keep these in `sealed-evaluation/`. |
| Runtime | [Comparison settings and checkpoint locations](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/pins.json), A and B weights and configurations, tokenizer, chat template, dependency lock, [training and inference tools](../pilot-3/) and [run record template](../run-details-example.txt). |

Copy the associated source editions, attribution, rights, review evidence and split manifests into the appropriate workspace. Include the tools needed to reproduce qualification, export and blind grading. Exclude C outputs and prior grades from review packets. Record the original path, Pilot 4 relative path and SHA-256 for each copy. Verify one answer per comparator per case against prompt, model and settings hashes.

**T1 gate.** Both inventories verify independently using only Pilot 4 paths. All 475 cases match the frozen splits and quotas, and all 525 historical answers match their prompts and model settings. From T2 onward, follow this plan and use only Pilot 4 copies as research inputs. Historical paths serve only as provenance.

**File locations.** Use the [Pilot 4 README](gpu_runbook.md) as the single execution runbook. Put stage-specific instructions under headings in that README, including T4 training and validation and T5 sealed inference. Keep scripts, the dependency lock and tests in Git. Keep datasets, model assets, review evidence, packages, returns and rental records in the private Pilot 4 artifact tree. Leave frozen stages unchanged.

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

**Local preparation.** Adapt copies of the T1 tools for D only in `pilots/tax-law/pilot-4/`. Update filenames, counts and hashes. Package `train-d.jsonl`, `validation.jsonl`, runtime files, scripts and checksums. Keep historical answers, A and B adapters and review records local. Verify the package and runbook, hand them to the owner and stop before rental.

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

**Sealed preparation.** The evaluator verifies the T4 freeze and 100 test prompts, prepares the prompt-only package with opaque IDs, and gives the owner the verified archive and digest. Stop before rental.

**Owner (RunPod).** On a separate private pod, generate only D’s 100 answers under the frozen T4 settings. Return outputs, logs and checksums directly to the evaluator.

**Sealed evaluation.** The evaluator verifies the return against the frozen prompts and settings. Independent reviewers regrade all four models under seal using the [shared rubric](#shared-evaluation).

**T5 gate.** Verify 100 new answers and 400 fresh blind grades. Publish only aggregate paired results and a recommendation in this plan. Keep case-level evidence sealed and close the pilot.

## Rental records

Both A40 pods were terminated on 30 December 2026. The reported prepaid balance decreases were **$0.60** for [T4](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261229-t4-validation-001/run-details.txt) and **$0.1869** for [T5](../../../artifacts/reasoning-foundry/tax-law-pilot-4/20261230-t5-return-001/run-details.txt), about **$0.79** combined. These estimates come from separate before-and-after readings. The retained evidence includes verified extractions and checksum sidecars. Both return archives were removed after verification.

For each rental, verify the input checksums before execution and the returned archive and extracted files locally. Terminate the pod and remove remote storage. Use the [shared run-record template](../run-details-example.txt) for a fresh `run-details.txt` alongside each return.

## Shared evaluation

For each case, independently shuffle the four answers and hide model identities and previous grades. Grade all **700 answers** afresh against the same references, including capped responses as returned. Freeze each split’s grades before revealing model identities.

**Include this instruction in every validation and test grading prompt.** Apply the same four criteria to all four answers. Use the reference as a guide to the expected legal outcome. Check every substantive claim, intermediate deduction, calculation and conclusion against the supplied facts and source excerpts. Accept other valid approaches and supported deductions omitted from the reference. Assess errors anywhere in the answer, even when the conclusion is correct. Ignore length, step count, section order and similarity to the reference wording.

Award one point each for a supported conclusion, application to decisive facts, faithful citation of the applicable source and correct handling of missing evidence or limits. Count an answer once as critical if it contains any unsupported tax conclusion or cites a source that contradicts the answer. A full pass requires 4/4 and no critical error. Step count and answer order earn no points.

Report validation and test separately. Use the **mean test score out of four** as the primary outcome. For D minus each comparator, resample matched cases within each sujet 20,000 times (seed 20261228). Report the observed mean paired difference and a 95% interval using the 2.5th and 97.5th percentiles of the resampled means. Treat a D–B interval including zero as inconclusive. Report full passes, critical answers and the four criterion counts. Highlight any increase in critical errors. Record the review method and limitations, including visible answer style and the single training run.
