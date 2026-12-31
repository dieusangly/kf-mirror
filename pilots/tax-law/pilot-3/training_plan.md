# Tax Law — Pilot 3 training plan and results

[All pilots](../../README.md#french-tax-law) · [GPU runbook](gpu_runbook.md) · [Approval record](#rights-confirmation)

## Status

**Pilot 3 completed on 28 December 2026.** Neither richer explanations nor more training cases established a clear score gain. Retain A as the efficiency baseline and the base model as the reasoning comparator. All four models remain restricted to research. [Sealed test results](#sealed-test-results)

| Stage | Execution | Status | Evidence |
| --- | --- | --- | --- |
| T1 · Initialization and sources | Local preparation | Passed | Reproduced 300 qualified rows and verified Trial A. At 31 Dec 2024, 137 editions support 95 release and 20 reserve opportunities per sujet. All 45 cells covered, 515 fresh families, 60 train variants and no leakage flags. [Imports](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t1-sources-001/import-manifest.json) · [Register](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t1-sources-001/source-register.v1.json) · [Matrices and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t1-sources-001/README.md) · [Limits](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t1-sources-001/gaps.md) · [Checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t1-sources-001/checks.json) · [Evaluator summary](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t1-sources-001/leakage-summary.json) |
| T2 · Cases and review | Local drafting and review | Passed | Independent blind review accepted 300 enriched and 475 new cases after 46 rejected versions were corrected and rereviewed. All 45 cells, 60 single-fact train variants and 100 reserves verified. No replacements or open holds. No leakage flags. Prior comparisons used 350 verified full inputs and 125 release briefs, plus all 100 reserves. [Handoff and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t2-cases-001/README.md) · [Checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t2-cases-001/checks.json) · [Private decisions](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t2-cases-001/decisions.json) · [Evaluator summary](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t2-cases-001/evaluator-summary.json) |
| T3 · Qualification and export | Local qualification | Passed | All 775 reviewed versions qualified in 20 batches across 655 families. All quotas met, zero duplicates, cross-split families, holds or replacements. Reproduced 300 B, 600 C, 75 validation and 100 sealed test rows. B is the exact byte prefix of C. Longest row 2,888 of 4,096 tokens. [Gate](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/checks.json) · [Manifest](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/manifest.json) · [Coverage](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/coverage.json) · [Evaluator summary](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/evaluator-summary.json) · [Handoff and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t3-export-001/README.md) |
| T4 · Fine-tuning and validation | Local preparation → owner (RunPod) → offline evaluation | Passed | Verified 900 updates, four checkpoint pairs and 75 complete sets of four blind grades. Froze the base revision, A, epoch-2 B and C, and generation settings. [Validation results](#validation-results) · [Checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/checks.json) · [Comparison pins](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/pins.json) · [Private replay](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/README.md) |
| T5 · Sealed evaluation | Sealed preparation → owner (RunPod) → sealed evaluation | Complete | 400 verified grades, 80 independent second readings and 26 blind adjudications. [Review and agreement](#verification-and-review) |

## Next action

**Outstanding review.** The owner confirmed that no qualified French tax expert was available. There are no expert findings or sign-off. Independent AI review and adjudication are complete.

When an expert is available, have them apply the T4 rubric to the separately shuffled 20-case sample inside the [sealed evaluator](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-evaluation-001/sealed-evaluation/README.md), without model identities or prior grades. Preserve the frozen evaluation. Record findings and reconcile changes in a separate sealed version, then update the aggregates and recommendation.

## Objective

Measure whether richer legal explanations and additional training cases improve the local Qwen3.5-9B tax law model. [Pilot 2 results](../pilot-2/training_plan.md#sealed-test-results)

| Model | Training data | Purpose |
| --- | --- | --- |
| Base | Unmodified pinned checkpoint | Reference |
| Trial A | Pilot 2 selected adapter, trained on 300 original cases | Existing fine-tuning reference |
| Trial B | Same 300 cases with richer reviewed explanations | Measure the effect of improved explanations |
| Trial C | Trial B's 300 rows plus 300 new cases with rich explanations | Measure the effect of additional data |

## Dataset targets

The release retained the five sujets and difficulty allocations from [Pilot 2](../pilot-2/training_plan.md#case-targets).

| Sujet | Trial B train | New train | Trial C train | Fresh validation | Fresh test | New reserves |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Régime mère-fille | 60 | 60 | 120 | 15 | 20 | 20 |
| Déductibilité des charges | 60 | 60 | 120 | 15 | 20 | 20 |
| Déficits fiscaux | 60 | 60 | 120 | 15 | 20 | 20 |
| TVA — droit à déduction | 60 | 60 | 120 | 15 | 20 | 20 |
| Procédures fiscales | 60 | 60 | 120 | 15 | 20 | 20 |
| **Total** | **300** | **300** | **600** | **75** | **100** | **100** |

Each sujet used the same difficulty quotas and reserve allocation, verified against the [Pilot 2 T2 quota checks](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t2-briefs-001/checks.json).

| Split per sujet | Facile | Moyen | Difficile | Reserve (F/M/D) |
| --- | ---: | ---: | ---: | --- |
| Trial B · imported train | 18 | 30 | 12 | — |
| New train | 18 | 30 | 12 | 4 / 6 / 2 |
| Trial C · combined train | 36 | 60 | 24 | 4 / 6 / 2 (shared with new train) |
| Fresh validation | 3 | 7 | 5 | 1 / 1 / 1 |
| Fresh test | 4 | 10 | 6 | 1 / 2 / 2 |

The 775 release cases comprise 300 enriched originals and 475 new cases. The 100 reserves (60 train, 15 validation, 25 sealed test) retain their assigned sujet, split and difficulty.

## Rights confirmation

**Owner clarification, 23 December 2026.** Pilot 3 proceeds under the standing rights conditions established for Pilot 2, extended to the full Pilot 3 workflow. The GPU rental budget is uncapped. Authorization covers:

- Reuse and enrichment of Pilot 2 assets, and preparation, independent review and export of new cases from admitted sources.
- Private internal fine-tuning, evaluation and use of the resulting adapters.
- Private RunPod GPU rentals and upload of qualified training and validation rows for training, validation scoring and inference.
- Separate private sealed-test inference using only questions, facts, permitted evidence and opaque IDs. Retain reference answers, grading materials, ID mappings and reserves in the sealed evaluator.

Apply this standing authorization throughout T1–T5 and record its hash at export. Preserve source licences, publisher attribution, applicable editions and provenance. Admit only sources and uses covered by the authorization. Replace unsuitable candidates with cleared alternatives. [Pilot 2 rights precedent](../pilot-2/training_plan.md#rights-confirmation)

## T1 · Initialization and sources

Runs follow the [private artifact policy](../../../artifacts/README.md) under `artifacts/reasoning-foundry/tax-law-pilot-3/YYYYMMDD-tN-stage-001/`. Evaluator materials remain in separate sealed directories.

The import manifest binds independent copies of Pilot 2’s qualified training records, prompts, review decisions, source editions, licences, provenance, selected adapter, runtime pins and aggregate results to their original paths and hashes. Use the T1 manifest to verify the selected files. The imported Pilot 2 inventories also list intentionally excluded files and serve as provenance. The evaluator checked fresh families against prior splits and reserves under seal.

Source selection used the edition applicable to each case at the 31 December 2024 reference date. Families were assigned to splits before drafting. Controlled variants changed one decisive fact and stayed with their training family. Validation and test used independent families.

## T2 · Cases and review

The enriched cases retained their original questions, facts, permitted evidence, difficulty and supported conclusions. Explanations linked decisive conditions and sources to the facts, exceptions, calculations and limits. New release and reserve cases followed the same approach.

Independent review covered each exact release case, answer and explanation version. Rejected versions required correction and a fresh review before qualification. Test cases and reserves stayed sealed.

## T3 · Qualification and export

Only independently accepted versions that passed batch qualification counted toward quotas. The frozen manifest binds split and family metadata, rights, review evidence, coverage, eligibility and file hashes. Export followed the [Pilot 2 conversational format and tokenizer checks](../pilot-2/training_plan.md#t4-release-checks), including label masking, complete answers and end tokens, and length checks without truncation.

| File | Rows | Access |
| --- | ---: | --- |
| `train-b.jsonl` | 300 | Qualified enriched Pilot 2 cases |
| `train-c.jsonl` | 600 | All Trial B rows byte-identical, plus 300 new cases |
| `validation.jsonl` | 75 | Fresh common validation set |
| `test.jsonl` | 100 | Sealed evaluator only |

## T4 · Fine-tuning and validation

**Local preparation.** The [frozen package](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-training-001/SHA256SUMS) passed the private T3 replay, Trial A verification and all 975 row checks, covering exact B inclusion, masking and complete answers and end tokens. The longest row used 2,888 of 4,096 tokens. [Pilot 3 operator guide and replay](gpu_runbook.md#t4-training-and-validation)

**Training and generation.** B and C used fresh BF16 LoRA adapters on `Qwen/Qwen3.5-9B` revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a`, learning rate `1e-4` and two epochs. The [shared settings and token counts](gpu_runbook.md#expected-work) yielded 300 updates for B and 600 for C. Base, A and both epoch-2 adapters answered the same 75 validation prompts with identical decoding settings.

**Verified run · 28 December 2026.** On one A40, the timed training epochs took 58 min 32 s and the generation batches took 68 min 6 s. The owner noted about 2 h 31 min from training start through validation completion. The base model hit the generation cap once. All adapter answers terminated normally. The owner recorded a $1.76 balance decrease ($101.85 to $100.09) and declined further itemization. Billed runtime remains unconfirmed. [Run record](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-validation-001/run-details.txt)

| Model used for validation generation | Validation loss | Next-token accuracy |
| --- | ---: | ---: |
| Base | 1.259 | 75.15% |
| A · Pilot 2 | 0.752 | 84.40% |
| B · epoch 2 | 0.735 | 84.77% |
| C · epoch 2 | 0.556 | 87.98% |

These token-level scores use the same 21,067 supervised reference tokens. [Base and A scores](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-validation-001/results/references.json) · [Epoch metrics](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-validation-001/results/training.json)

**Offline evaluation · 28 December 2026.** The return archive matched the run record’s SHA-256 and every extracted file before the archive was removed outside this evaluation. The frozen T4 verifier passed on the retained results. The validation file matched the T3 export byte for byte. [Local preparation checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-training-001/checks.json) · [Return inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-validation-001/results/SHA256SUMS)

**Shared validation and test rubric.** The Pilot 2 rubric awards one point each for a supported conclusion, application to decisive facts, faithful citation of the applicable source, and correct handling of missing evidence or limits. Unsupported tax conclusions and citations to sources that contradict the answer are critical errors. A full pass requires all four points and zero critical errors.

### Validation results

The [private evaluation inventory](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/SHA256SUMS) has SHA-256 `84e7ec012ce6d8079115eb17d72d3b37140f781592395588f370d5306281ec5f`.

One AI grader scored each prompt’s four answers in independently randomized order against the common reference. The grader froze all 300 grades privately before matching answers to models. All 75 sets contained one answer from each model. The capped answer was graded as returned. Each answer with one or more critical errors counts once.

| Model | Mean / 4 | Full passes / 75 | Answers with critical errors / 75 |
| --- | ---: | ---: | ---: |
| Base | 1.52 | 4 | 69 |
| A · Pilot 2 | 1.67 | 14 | 48 |
| B · epoch 2 | 1.77 | 16 | 50 |
| C · epoch 2 | 1.75 | 12 | 52 |

| First model vs second | Mean difference | Paired 95% interval | Higher / equal / lower | Change in full passes | Change in critical answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| A vs base | +0.15 | −0.20 to +0.51 | 25 / 24 / 26 | +10 | −21 |
| B vs A | +0.11 | −0.23 to +0.44 | 24 / 31 / 20 | +2 | +2 |
| C vs B | −0.03 | −0.32 to +0.25 | 25 / 27 / 23 | −4 | +2 |

B had the highest mean and most full passes. A had the fewest answers with critical errors. All three intervals include zero. Differences use unrounded scores. The intervals reflect sampling across prompts (20,000 paired bootstrap draws) and exclude grading uncertainty. Answer length and style remained visible. [Private aggregates](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/aggregate.json) · [Grade freeze](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t4-evaluation-001/freeze.json)

## T5 · Sealed evaluation

**Sealed preparation · 28 December 2026.** T4 replay and all comparison pins passed before sealed access. All 100 shuffled prompts matched the qualified user messages and token hashes. The longest used 1,618 tokens. [Preparation checks](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-inference-001/checks.json) · [Inference runbook](gpu_runbook.md#t5-sealed-inference)

**Verified owner run · 28 December 2026.** One A40 ran the base, A and epoch-2 B and C on identical inputs. The 136 timed generation batches took 56 min 23 s. All 400 answers terminated normally. The owner reported a $0.82 balance decrease ($100.09 to $99.27). Itemized charges and billed time remain unconfirmed.

The owner confirmed that both T4 and T5 pods were terminated, all remote files were deleted and no storage remained. RunPod Billing Explorer confirmed **$2.612** for both Pilot 3 rentals on 28 December 2026. The observed balance decreases totaled $2.58 ($1.76 for T4 and $0.82 for T5). The daily bill does not allocate the $0.032 difference between rentals.

**Sealed replay.** The downloaded archive matched the terminal digest, checksum sidecar and every extracted file before removal. Retain the sidecar, run record and verified results under seal. From the repository root, verify both inventories and run the frozen local verifier without loading a model.

```bash
(
  set -euo pipefail
  pilot="$PWD/artifacts/reasoning-foundry/tax-law-pilot-3"
  prep="$pilot/20261228-t5-inference-001"
  py="$PWD/.venv/bin/python"
  cd "$prep"
  echo 'ae3fe4e6fae9f08f6f882a61b40f711869f58b478b3247f49066c57396efb85a  SHA256SUMS' | sha256sum -c -
  sha256sum --strict --quiet -c SHA256SUMS
  cd "$pilot/20261228-t5-return-001/sealed-evaluation"
  echo '4d7a8b64bc2e39daafa6ac7131ffc58ff414cd82c0704393b05370b62bdeca4b  results/SHA256SUMS' | sha256sum -c -
  (cd results && sha256sum --strict --quiet -c SHA256SUMS)
  "$py" -B "$prep/input/inference.py" verify
)
```

### Sealed test results

**Decision.** Do not promote B or C. Even the lowest observed critical-error rate was 50%, which rules out relying on any model for unsupervised tax advice.

- **Richer explanations (A → B).** B scored 0.09 points lower, gained one full pass and had nine more critical answers. It used 92 more tokens and 2.00 more seconds per answer. Both models supported 49 conclusions.
- **Additional cases (B → C).** C supported seven more conclusions and gained 0.14 points, but lost four full passes and had the same critical count. It used 25 fewer tokens per answer. Neither training comparison established a mean score gain.
- **Base comparison.** Base had the highest mean, most full passes and most supported conclusions. A had the fewest critical answers and shortest generation time. The estimated reduction of ten critical answers versus base remains uncertain. A correct main conclusion can coexist with an unsupported additional tax claim.

#### Overall results

Each model answered the same 100 cases. Full passes, answers with at least one critical error and the four criterion awards are counts out of 100. Length and time are means per answer. Tokens include the end marker. All answers terminated normally.

| Model | Mean / 4 | Full | Critical | Conclusion | Facts | Citation | Limits | Tokens | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 2.69 | 39 | 60 | 73 | 94 | 62 | 40 | 758.6 | 19.09 |
| A | 2.47 | 36 | 50 | 49 | 82 | 66 | 50 | 138.7 | 3.68 |
| B | 2.38 | 37 | 59 | 49 | 83 | 59 | 47 | 230.6 | 5.68 |
| C | 2.52 | 33 | 59 | 56 | 84 | 63 | 49 | 205.6 | 5.37 |

#### Paired differences

Each comparison subtracts the second model from the first on the same cases. Brackets give 95% paired bootstrap intervals. Higher, tied and lower count case scores. Changes in pass, critical and criterion rates are percentage points (pp). Positive critical differences mean more errors.

| Comparison | Δ score | Higher / tied / lower | Δ full (pp) | Δ critical (pp) |
| --- | ---: | ---: | ---: | ---: |
| A vs base | −0.22 [−0.47, +0.03] | 22 / 39 / 39 | −3 [−14, +8] | −10 [−21, +1] |
| B vs base | −0.31 [−0.58, −0.04] | 24 / 38 / 38 | −2 [−12, +8] | −1 [−11, +9] |
| C vs base | −0.17 [−0.45, +0.11] | 30 / 39 / 31 | −6 [−17, +5] | −1 [−13, +11] |
| B vs A | −0.09 [−0.36, +0.17] | 25 / 51 / 24 | +1 [−9, +11] | +9 [0, +18] |
| C vs B | +0.14 [−0.15, +0.43] | 27 / 48 / 25 | −4 [−13, +5] | 0 [−10, +10] |
| C vs A | +0.05 [−0.24, +0.34] | 32 / 38 / 30 | −3 [−14, +8] | +9 [−1, +20] |

| Comparison | Δ conclusion | Δ facts | Δ citation | Δ limits | Δ tokens | Δ seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A vs base | −24 [−34, −14] | −12 [−20, −5] | +4 [−6, +14] | +10 [+1, +19] | −620.0 [−704.5, −538.7] | −15.412 [−17.575, −13.363] |
| B vs base | −24 [−34, −15] | −11 [−19, −3] | −3 [−14, +8] | +7 [−3, +17] | −528.0 [−611.0, −448.5] | −13.412 [−15.625, −11.352] |
| C vs base | −17 [−27, −7] | −10 [−17, −3] | +1 [−11, +13] | +9 [−4, +21] | −553.1 [−634.5, −474.9] | −13.718 [−15.924, −11.650] |
| B vs A | 0 [−9, +9] | +1 [−8, +10] | −7 [−16, +2] | −3 [−12, +6] | +92.0 [+83.1, +100.5] | +2.000 [+1.574, +2.424] |
| C vs B | +7 [−1, +15] | +1 [−7, +9] | +4 [−8, +15] | +2 [−10, +14] | −25.1 [−33.8, −16.1] | −0.306 [−0.615, −0.002] |
| C vs A | +7 [−3, +17] | +2 [−7, +11] | −3 [−14, +8] | −1 [−12, +10] | +66.9 [+56.7, +76.7] | +1.694 [+1.229, +2.112] |

#### Results by sujet

Each row covers 20 cases. Counts use a denominator of 20. Tokens and seconds are means per answer.

| Sujet | Model | Mean / 4 | Full | Critical | Conclusion | Facts | Citation | Limits | Tokens | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Régime mère-fille | Base | 2.55 | 6 | 13 | 14 | 18 | 12 | 7 | 709.7 | 18.41 |
| Régime mère-fille | A | 3.05 | 11 | 6 | 14 | 17 | 16 | 14 | 124.2 | 3.25 |
| Régime mère-fille | B | 2.55 | 8 | 11 | 11 | 18 | 11 | 11 | 212.8 | 5.70 |
| Régime mère-fille | C | 2.90 | 9 | 11 | 15 | 18 | 13 | 12 | 202.8 | 5.37 |
| Déductibilité des charges | Base | 2.65 | 8 | 12 | 15 | 19 | 11 | 8 | 805.3 | 22.05 |
| Déductibilité des charges | A | 2.25 | 6 | 14 | 8 | 18 | 11 | 8 | 160.6 | 4.42 |
| Déductibilité des charges | B | 2.60 | 8 | 11 | 10 | 17 | 14 | 11 | 259.6 | 5.96 |
| Déductibilité des charges | C | 2.35 | 6 | 12 | 10 | 16 | 12 | 9 | 228.9 | 5.84 |
| Déficits fiscaux | Base | 2.75 | 8 | 12 | 15 | 19 | 13 | 8 | 870.9 | 16.74 |
| Déficits fiscaux | A | 1.95 | 6 | 11 | 9 | 12 | 10 | 8 | 141.8 | 3.64 |
| Déficits fiscaux | B | 2.10 | 7 | 13 | 8 | 16 | 10 | 8 | 221.2 | 5.59 |
| Déficits fiscaux | C | 2.50 | 6 | 12 | 9 | 17 | 14 | 10 | 196.8 | 5.17 |
| TVA — droit à déduction | Base | 2.15 | 3 | 17 | 12 | 19 | 9 | 3 | 835.5 | 19.78 |
| TVA — droit à déduction | A | 2.25 | 6 | 11 | 8 | 17 | 12 | 8 | 150.5 | 3.79 |
| TVA — droit à déduction | B | 1.90 | 6 | 12 | 8 | 14 | 9 | 7 | 256.9 | 6.01 |
| TVA — droit à déduction | C | 2.10 | 3 | 15 | 10 | 15 | 10 | 7 | 227.4 | 5.34 |
| Procédures fiscales | Base | 3.35 | 14 | 6 | 17 | 19 | 17 | 14 | 571.9 | 18.49 |
| Procédures fiscales | A | 2.85 | 7 | 8 | 10 | 18 | 17 | 12 | 116.2 | 3.30 |
| Procédures fiscales | B | 2.75 | 8 | 12 | 12 | 18 | 15 | 10 | 202.8 | 5.13 |
| Procédures fiscales | C | 2.75 | 9 | 9 | 12 | 18 | 14 | 11 | 171.8 | 5.14 |

**Paired score differences out of four.** All within-sujet intervals for B versus A and C versus B include zero. The largest observed gain for C over B was in déficits fiscaux. In TVA, C earned only three full passes and had 15 critical answers.

| Sujet | A vs base | B vs base | C vs base | B vs A | C vs B | C vs A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Régime mère-fille | +0.50 [−0.10, +1.15] | 0.00 [−0.65, +0.65] | +0.35 [−0.20, +0.85] | −0.50 [−1.10, +0.05] | +0.35 [−0.30, +1.00] | −0.15 [−0.75, +0.45] |
| Déductibilité des charges | −0.40 [−0.95, +0.10] | −0.05 [−0.70, +0.55] | −0.30 [−0.90, +0.30] | +0.35 [−0.25, +0.95] | −0.25 [−0.80, +0.35] | +0.10 [−0.55, +0.80] |
| Déficits fiscaux | −0.80 [−1.40, −0.20] | −0.65 [−1.25, −0.05] | −0.25 [−0.85, +0.30] | +0.15 [−0.55, +0.75] | +0.40 [−0.25, +1.00] | +0.55 [−0.10, +1.15] |
| TVA — droit à déduction | +0.10 [−0.25, +0.45] | −0.25 [−0.75, +0.25] | −0.05 [−0.80, +0.65] | −0.35 [−0.90, +0.20] | +0.20 [−0.55, +0.90] | −0.15 [−0.90, +0.60] |
| Procédures fiscales | −0.50 [−1.10, +0.15] | −0.60 [−1.20, 0.00] | −0.60 [−1.25, +0.05] | −0.10 [−0.65, +0.40] | 0.00 [−0.70, +0.75] | −0.10 [−0.60, +0.45] |

#### Verification and review

Both pinned inventories and the frozen offline verifier passed on the retained results. The sealed mapping matched all 100 prompts to their qualified T3 references across 100 families. The T3 replay reproduced the export twice. No inference was rerun.

Three AI reviewers each graded 40 independently shuffled sets of four, eight per sujet. Before grading, the evaluator randomly selected four cases per sujet for a second independent reading (one facile, two moyen, one difficile). Reviewers worked independently without seeing earlier grades. A separate AI adjudicator resolved all 26 disputed answers across 13 cases against the supplied excerpts and references. All 400 grades were frozen before the model join.

On the 80 double-read answers, the reviewers agreed on all four criteria and the critical flag in **54/80** (67.5%). They agreed on the point total in 56/80, full pass in 78/80 and critical status in 77/80. Agreement was 78/80 for conclusion, 75/80 for facts, 68/80 for citation and 70/80 for limits. Mean absolute score disagreement was 0.36 points. Adjudication preserved the ranking by mean score from the first readings. [Expert review remains outstanding](#next-action).

#### Uncertainty and limits

- Intervals use the 2.5th and 97.5th percentiles of 20,000 paired resamples (seed 20261228). Scores, outcomes, criteria and length resample cases within each sujet, preserving equal weights. Differences use unrounded values. Intervals are exploratory, with no adjustment for multiple comparisons. Twenty cases per sujet give limited precision.
- Time divides each batch’s elapsed seconds equally among its answers. Overall comparisons resample 34 matched batches, including the final singleton, and recompute seconds per answer. The 136 batches totalled 3,382.88 seconds. These figures measure batched throughput on one A40 and exclude loading and pauses. A case’s allocation depends on its batch companions.
- The intervals omit grader uncertainty and variation across training runs. Style and length could suggest identity. Most cases had one reader, and AI reviewers may share biases. The benchmark measures performance on supplied excerpts at the frozen reference date. C also received more training updates than B, so the data-volume comparison includes extra training compute.

[Sealed replay instructions](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-evaluation-001/sealed-evaluation/README.md) · [Aggregate metrics and paired intervals for every sujet](../../../artifacts/reasoning-foundry/tax-law-pilot-3/20261228-t5-evaluation-001/sealed-evaluation/aggregate.json). The evaluation inventory SHA-256 is `b660fa1bca7c3d6e79f69f86818e9e559a510aa4588737616f6a75ea0f439d35`. Keep all review materials and identity keys under seal.
