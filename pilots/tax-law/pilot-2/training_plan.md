# Tax Law — Pilot 2 training plan

[All pilots](../../README.md#french-tax-law) · [GPU runbook](gpu_runbook.md) · [Approval record](#rights-confirmation)

## Status

| Stage | Status | Evidence or next action |
| --- | --- | --- |
| T1 · Sources | Passed · 18 Dec 2026 | At 31 Dec 2024, 109 editions support 115 opportunities per sujet (95 release and 20 reserve). [Register](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t1-sources-001/source-register.v1.json) · [Matrices and checks](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t1-sources-001/README.md) · [Scope limits](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t1-sources-001/gaps.md) |
| T2 · Case briefs | Passed · 18 Dec 2026 | 475 release briefs and 100 reserves. All 45 quota cells have replacements. All 575 briefs have dated source support. The 515 families stay within splits, with 60 train-only variants. Sealed test totals are 100 release and 25 reserve. [Private briefs and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t2-briefs-001/README.md) · [Quota and source checks](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t2-briefs-001/checks.json) |
| T3 · Draft and review | Passed · 18 Dec 2026 | 475 exact versions independently accepted (300 train, 75 validation, 100 sealed test). All 45 quota cells met, 415 families confined to one split, 60 single-change train variants, no unresolved reviews or replacements. [Private cases and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t3-cases-001/README.md) · [Train and validation checks](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t3-cases-001/checks.json) · [Review decisions outside test](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t3-cases-001/decisions.json) |
| T4 · Qualify and export | Passed · 18 Dec 2026 | 475 reviewed versions qualified, frozen and verified after export (300 train, 75 validation, 100 sealed test). All 45 quotas met. No duplicates, cross-split families, open holds or replacements. [Gate](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/qualification-gate.json) · [Private manifest](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/manifest.json) · [Coverage and token lengths](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/coverage.json) · [Checksums and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/README.md) |
| T5.1 · Prepare locally | Passed locally · 18 Dec 2026 | Both T4 file hashes and all 375 row hashes, lengths, prefixes and decoded labels verified. No shared families or duplicate prompts. [Runbook and local replay](gpu_runbook.md) · [Synthetic tests](test_pilot.py) · [Archived tool hashes](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-finetune-001/results/tools.sha256). GPU smoke checks passed in T5.2. |
| T5.2 · Train and generate validation answers | Execution passed · 21 Dec 2026 | Both trials completed with matching initial adapter and epoch-order hashes. Six adapters, eight validation metric sets, 525 unique answers (4 cap hits) and all checksums verified locally. [Rental cleanup](#rental-cleanup) · [Run record](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-finetune-001/run-details.txt) · [Results and checksums](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-finetune-001/results/SHA256SUMS) |
| T5.3 · Validation selection | Frozen · 21 Dec 2026 | 525 blind grades verified. `1e-4/epoch-2` led all six checkpoints with 1.80/4 versus 1.08 for base (+0.72 paired). No tie-break needed. Of 75 answers, 23 passed fully, 38 had critical errors and none hit the cap. [Comparison by sujet](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-selection-001/report.md) · [Frozen pins](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-selection-001/selection.json) · [Private evidence and replay](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-selection-001/README.md) |
| T5.3 · Sealed test preparation | Passed · 21 Dec 2026 | All 100 prompts matched their sources and used unique random IDs. All 15 quota cells, checksums and leakage checks passed. Every prompt fit the 16,384-token context with 4,096 tokens reserved for output. |
| T5.3 · Private test inference | Verified · 21 Dec 2026 | Verified all 200 unique answers against the model, prompt and settings hashes. Archive and extracted file checksums passed. The owner confirmed test pod termination. |
| T5.3 · Blind test grading | Complete · 21 Dec 2026 | Graded 100 pairs and independently verified the totals. [Test results](#sealed-test-results) · [Time and cost](#time-cost-and-artifact-paths) |

## Sealed test results

The frozen `1e-4/epoch-2` adapter averaged **1.48/4** versus **1.33/4** for the base model. The paired gain fell from +0.72 on validation to **+0.15 on test**. Full passes rose from 2 to 22, but **57 of 100 adapter answers contained a critical error**. These results do not support unsupervised use for tax decisions.

Higher/equal/lower compares the adapter’s score with the base score on each case. The last three columns show **base/adapter** counts. Each answer counts once under Critical if it contains any critical error. Both capped answers are included.

| Sujet | Pairs | Base | Adapter | Paired Δ | Higher/equal/lower | Full passes | Critical | Cap hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Overall | 100 | 1.33 | 1.48 | +0.15 | 39/27/34 | 2/22 | 95/57 | 2/0 |
| Régime mère-fille | 20 | 1.35 | 1.35 | 0.00 | 8/5/7 | 0/5 | 20/11 | 2/0 |
| Déductibilité des charges | 20 | 1.75 | 1.50 | -0.25 | 5/9/6 | 2/4 | 18/12 | 0/0 |
| Déficits fiscaux | 20 | 1.20 | 1.35 | +0.15 | 8/4/8 | 0/2 | 20/10 | 0/0 |
| TVA — droit à déduction | 20 | 1.30 | 1.05 | -0.25 | 6/4/10 | 0/4 | 18/16 | 0/0 |
| Procédures fiscales | 20 | 1.05 | 2.15 | +1.10 | 12/5/3 | 0/7 | 19/8 | 0/0 |

The largest gain was in procédures fiscales (+1.10). The adapter lost 0.25 points each on déductibilité des charges and TVA. It earned more points for evidence and limits (43 vs 4) and faithful citation (33 vs 18), but fewer for applying the law to the facts (38 vs 67) and reaching supported conclusions (34 vs 44).

Three AI reviewers divided the cases, with one reviewer grading both answers per case using the [validation rubric](#t53--codex-selects-the-checkpoint-and-grades-the-comparison). Answer order was randomized within each pair. Style and length remained visible. Model identities stayed hidden until grades were frozen. The independent check verified arithmetic only. Reviewer agreement was not measured.

## Rental cleanup

The owner confirmed that both pods were terminated, all remote files were deleted and no storage remained. Keep the test run record and case-level evidence under seal.

## Objective

Compare **two fresh Qwen3.5-9B LoRA adapters** trained on the same **300 qualified cases** at different learning rates. Use **75 validation cases** to choose one of six epoch checkpoints, then compare it with the base model on **100 sealed test cases**.

## Case targets

| Sujet | Training | Validation | Test | Release total | Reserve |
| --- | ---: | ---: | ---: | ---: | ---: |
| Régime mère-fille | 60 | 15 | 20 | 95 | 20 |
| Déductibilité des charges | 60 | 15 | 20 | 95 | 20 |
| Déficits fiscaux | 60 | 15 | 20 | 95 | 20 |
| TVA — droit à déduction | 60 | 15 | 20 | 95 | 20 |
| Procédures fiscales | 60 | 15 | 20 | 95 | 20 |
| **Total** | **300** | **75** | **100** | **475** | **100** |

| Split per sujet | Facile | Moyen | Difficile | Reserve briefs |
| --- | ---: | ---: | ---: | ---: |
| Training | 18 | 30 | 12 | 12 |
| Validation | 3 | 7 | 5 | 3 |
| Test | 4 | 10 | 6 | 5 |

- Classify case briefs as **Sujet → Tâche → Cas**. Reuse task definitions that fit the selected sources. Define any missing task in its brief.
- Aim for approximately 20% controlled variants among training cases, adjusting the proportion to source coverage and pedagogical value. Each variant changes a decisive fact such as a date, amount, or missing document. Assign families to splits before drafting and keep related cases, including near-duplicates and variants, together. Use independent base cases for validation and test.
- Use `validation` in split metadata, metrics and filenames. Translate it to `dev` only at an existing consumer interface that requires it. [Legacy split check](../../../src/knowledge_foundry/applications/contributors/case_edition.py)

| Difficulty | What the case requires |
| --- | --- |
| **Facile** | Apply an explicit rule to a few clearly stated facts. |
| **Moyen** | Combine linked conditions, handle an explicit exception, or work through a date or calculation. |
| **Difficile** | Combine several explicit rules, documents, or periods in a longer verifiable solution. |

## Rights confirmation

> **Owner confirmation, 17 December 2026.** The project owner confirms that Pilot 2 has the rights required for the planned private internal workflow from T1 to T5. This covers admitted sources, preparation and review of cases, answers and explanations, dataset qualification and export, fine-tuning, evaluation, and internal use of the Qwen3.5-9B adapter. The owner also confirms the right to upload the qualified `train.jsonl` and `validation.jsonl` to a private RunPod workspace and authorizes GPU rental for the planned T5 trials.

**Owner clarification, 18 December 2026.** Validation and test answer generation may run on private RunPod GPUs. After checkpoint selection, the sealed evaluator may send only the test questions, facts and permitted evidence with opaque IDs to a separate private inference pod. Keep `test.jsonl`, reference answers, grading materials, ID mappings, packets and reserves in the sealed evaluation workspace. Return generated test answers directly there. Record region, GPU configuration and actual cost for each rental.

This standing approval covers all stages within the documented scope. Reuse it across T1–T5 and seek new authorization only if the material, terms, intended use, or spend goes beyond that scope. Record the confirmation hash at export and retain the source licences, publisher attribution, edition dates, URIs, and checksums. [LEGI dataset and licence](https://www.data.gouv.fr/datasets/legi-codes-lois-et-reglements-consolides)

### Archived confirmation for replay

The T4 verifier hashes the original paragraph below (commit `7db31b3`). The [current wording](#rights-confirmation) reflects the later edit in `891249b`.

**Owner confirmation, 17 December 2026.** The project owner confirms that Pilot 2 has the rights required for the planned private internal workflow from T1 to T5. This covers admitted sources, preparation and review of cases, answers and explanations, dataset qualification and export, fine-tuning, evaluation, and internal use of the Qwen3.5-9B adapter. The owner also confirms the right to upload the qualified `train.jsonl` and `validation.jsonl` to a private RunPod workspace and authorizes GPU rental for the planned T5 trials within the documented budget.

## Dataset preparation (T1–T4)

### T1 source selection

- Record the batch reference date. Expand each of the five sujets beyond [Pilot 1's source scope](../pilot-1/training_plan.md#35-reference-date-and-source-scope), covering additional substantive rules, applications and exceptions. Start with official, versioned statutes and regulations. Add dated BOFiP or other official guidance where relevant, and identify its authority separately.
- Select only the texts needed to support the intended tasks, including decisive cross-references and transitional rules. Record the publisher and authority, official URI, edition and effective dates, original file hash, passage locators and reuse conditions. Verify attribution, passage locators and the edition applicable to each case's facts.
- Build a coverage matrix for each sujet, identifying supported case opportunities by task, decisive facts or reasoning, source passages, difficulty and outcome. Vary rule applications, exceptions, calculations or dates, error correction, boundary conditions and missing evidence where relevant. Count a new family only for a materially different legal issue, decisive factual pattern or reasoning requirement. Count controlled variants separately.
- **T1 gate:** demonstrate source support for at least **115 sufficiently varied case opportunities per sujet** (95 release cases and 20 reserves), covering the planned splits and difficulty levels. Compare coverage with Pilot 1 and verify that each expected conclusion can be independently checked from the selected texts. Expand the official sources further or resolve gaps before accepting T1.

### T2 briefs and T3 review

T2 produces 575 short briefs (475 release slots and 100 reserves). Distribute reserves by split and difficulty so they can replace rejected cases in the same slots. Keep test briefs and reserves sealed. Record the sujet and task, case ID, split, difficulty and rationale, family and base/variant link, applicable source passages, synthetic fact outline, and intended outcome. For a variant, identify the decisive fact to change.

In T3, draft the complete dossier, question, answer and source-linked explanation. Use questions whose answers follow from the applicable texts and stated facts. Give the independent reviewer only the case facts, question and permitted sources until the independent answer is recorded. Accept the exact reviewed versions or correct and review again. Replace cases dependent on a disputed interpretation or unresolved source gap with reserve briefs in the same slots.

### T4 release checks

1. Run **T3 review, then T4 qualification** for each batch. Count cases in a ledger by sujet, task, split, difficulty, family, and qualification status. A case fills a slot once both stages pass.
2. Fill open slots by sujet, split, and difficulty through another T3–T4 pass. Use reserve briefs first and add more cleared briefs if needed.
3. Freeze and publish only when the checks confirm **475 qualified cases, all release quotas met, zero duplicates or cross-split family overlap, and zero unresolved rights or review holds among the released cases**. Verify that replacements preserve task and outcome diversity within each sujet. Keep extra qualified cases in reserve. Publish the exact-version manifest, frozen split, coverage, eligibility ledger, and file checksums with the JSONL.
4. Record source and case versions, independent review and rights decisions, split and family, and the training checkpoint and format. Omit execution identities, generation model and effort, and session details from configurations, records, manifests, reports, and dataset text. Verify the approved packets and exported files against this rule. Keep sealed test material under separate access controls.

| File | Rows | Access and use |
| --- | ---: | --- |
| `train.jsonl` | 300 | One reviewed example per case for weight updates |
| `validation.jsonl` | 75 | One reviewed example per case for metrics and checkpoint selection |
| `test.jsonl` | 100 | Sealed evaluator data. The runner receives the question, facts, and permitted evidence. The evaluator keeps the reference answer and rubric. |

Each JSONL row has one `user` message in `prompt` with the question, facts, and permitted passages, and one `assistant` message in `completion` with the reviewed answer and source-linked explanation. Render with the pinned tokenizer and template using `enable_thinking=False`. Check that the rendered prompt is a token prefix, the full answer and `<|im_end|>` are present, and the length fits the 32,768-token export screen. Record token lengths and verify the actual runtime limit during the smoke test before training. If a row is too long, review a shorter evidence selection that preserves the decisive material or replace the case.

### Split export

Export each split from its own approved qualification packet. Use its recorded digest from the qualification ledger and the shared frozen metadata. Set `QWEN_FILES` to the directory containing `tokenizer.json` and `chat_template.jinja` from the pinned checkpoint below. Run the test export within the sealed evaluation workspace. [Split exporter](../../../scripts/training/export_tax_law_dataset.py)

```sh
PYTHONPATH=src .venv/bin/python -B scripts/training/export_tax_law_dataset.py export \
  --packet "$PACKET" --packet-sha256 "$PACKET_SHA256" \
  --frozen-split "$FROZEN_SPLIT" --qwen-files "$QWEN_FILES" --output "$OUTPUT"
```

- The frozen metadata has a `cases` list with `case` (`id@version`), `case_sha256`, `dossier_sha256`, `group`, `split`, and `variant_of` (base case version or `null`). Compute the hashes with `stable_hash(case)` and `duplicate_key(case)`. The file covers all splits and contains metadata only.
- The packet has `split`, `frozen_split_sha256`, and a `cases` list for that split. Each entry has the `case`, `answer`, `explanation`, `excerpts` keyed by passage version, `editions` keyed by source version, and `open_holds: []`. The excerpt entries provide `source` and `excerpt` and the edition entries provide `edition`. The `review` has `decision: accepted` and `independent: true`. The `rights` entry has `decision: cleared` and the hash of the shared owner confirmation as `evidence_sha256`. Both decisions carry `targets` from `pin_records` for the exact case, answer, and explanation.

## T5 training and evaluation

### T5.1 · Codex prepares the local package

Use the [trainer](train.py) and [runbook](gpu_runbook.md) with a fresh [run record](../run-details-example.txt) per rental for the [T4 release](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/manifest.json). Verify both file hashes and all 375 rows locally. Use `Qwen/Qwen3.5-9B` revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a` throughout. Pin the tokenizer, template, trainer, runtime and hardware settings.

| Limit | Setting | Check |
| --- | ---: | --- |
| Training and validation scoring | 4,096 total tokens | Include prompt, answer and terminator. The longest T4 rows are 2,786 train and 3,809 validation. |
| Validation and test generation | `max_new_tokens=4096` | Allow up to 4,096 new tokens per answer. Stop at the chat terminator and record length and stop reason. |
| Inference context | 16,384 tokens | Check that every rendered prompt plus the full output allowance fits. Reject overflow without truncation. |

Apply the chat template once with `enable_thinking=False` and packing off. Verify decoded labels on short and long rows. Mask the prompt, assistant header, empty thinking block, trailing separator and padding with `-100`. Score the full reference answer and its end token. Test the inference command with synthetic prompts only. Hand the owner a JupyterLab checklist and stop before deployment.

### T5.2 · Owner runs training and validation on RunPod

Use **two commands on the same private A40 (48 GB) pod**. Training saves every checkpoint before answer generation starts. Exiting the trainer releases GPU memory. The inference command checks the saved adapters and can resume interrupted batches without repeating training. Run both commands before shutting down the pod.

1. Check the live rental quote and deploy through the RunPod website. In JupyterLab, upload the prepared tools, `train/train.jsonl` and `validation/validation.jsonl`. Verify hashes. Smoke-test short and long rows, finite loss, an adapter weight update, memory fit, throughput, reload and termination. Time a representative validation batch for the cost estimate.
2. **Train both trials** with one command, first at `5e-5` and then at `1e-4`, for three epochs each. Reload the pinned base and initialize a fresh BF16 LoRA, optimizer and scheduler for each trial. Keep the seed, data order, batch size and schedule identical. Only train rows update weights. Log training loss by step and epoch. Measure validation loss and exact next-token accuracy on reference answer tokens before training and after each epoch. Save and hash each adapter by trial and epoch. Complete both trials before grading.
3. **Generate 525 validation answers** with one command. Run the same 75 prompts through the unmodified base once and each of the six saved adapters independently. Use identical deterministic decoding and exclude reference completions from inputs. Resume only missing outputs with matching model, prompt and settings hashes. Verify one answer per prompt per model, with 75 baseline and 450 checkpoint answers.
4. Download the adapters, metrics, answers and logs. Verify checksums and completeness locally, then terminate the pod and complete the run record from the logs, console details and billing history. Grade offline to avoid idle GPU time.

### T5.3 · Codex selects the checkpoint and grades the comparison

1. Codex grades all 525 validation answers blind. Use the base as a reference. Select the checkpoint with the highest mean legal rubric score across both trials, breaking ties by lower validation loss. Record the learning rate, epoch and rationale.
2. **Freeze the selected adapter hash and generation settings before opening test inputs.** In the sealed workspace, prepare 100 prompt-only records under the [owner clarification](#rights-confirmation). Verify their contents, lengths and checksums there. Keep the mapping and reference answers local.
3. The owner deploys a separate private inference pod on the RunPod website and uses JupyterLab to upload the inference tools, selected adapter and prompt-only records. Run the pinned base and selected adapter on identical inputs and settings for 200 answers. Download outputs and checksums directly into the sealed workspace, verify completeness, remove remote copies and terminate the pod. Complete the run record under seal from the logs, console details and billing history.
4. Codex grades the paired answers blind under seal. Record mean scores out of 4, paired differences, full passes, critical errors and cap hits overall and by sujet. Keep case-level results sealed and share only aggregate results.

Use the same rubric for validation and test. Award one point each for the supported conclusion, application to decisive facts, faithful citation of the applicable source, and correct handling of missing evidence or limits. A full pass requires all four points and no critical error. Count any unsupported tax conclusion or citation to a text that contradicts the answer as a critical error.

## Time, cost, and artifact paths

The [T4 measurements](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261218-t4-export-001/coverage.json) give **382,683 train tokens per epoch**, **1,148,049 per trial** and **2,296,098 across both trials** before padding. The A40 averaged **667 input tokens/s** across six timed epochs. Both pods used a 50 GB container disk and a 60 GB volume disk.

RunPod Billing Explorer confirmed **US$2.908** for both Pilot 2 rentals on 21 December 2026. The balance decreases by stage come from the owner’s corrected readings (US$104.75, 103.95, 102.94 and 101.85), which supersede the earlier sealed readings. The daily bill does not allocate the US$0.008 difference between rentals.

| Stage | Logged time (min) | Balance decrease (US$) |
| --- | ---: | ---: |
| [Training](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-finetune-001/results/training.json) · three epochs at each learning rate | 57.33 | 0.80 |
| [Validation generation](../../../artifacts/reasoning-foundry/tax-law-pilot-2/20261221-t5-finetune-001/results/validation.log) · 75 base and 450 checkpoint answers | 83.74 | 1.01 |
| Test generation · 100 base and 100 selected-adapter answers | 74.84 | 1.09 |
| **Total** | **215.91** | **2.90** |

Logged times cover the training epochs and generation batches, excluding setup, model reloads, validation scoring, checkpoint saves, transfers and confirmation pauses. Validation averaged 39.83 s per base answer and 3.31–6.91 s per checkpoint answer.

Test inference used 100 answers per model in batches of up to three. From the sealed `answers.jsonl` and `test.log`, output tokens/sec divides generated tokens (including the end token when present) by total timed batch seconds. Seconds/answer divides those seconds by the number of completed answers.

| Metric | Base model | Selected adapter |
| --- | ---: | ---: |
| Generation time (min) | 67.95 | 6.89 |
| Average output tokens/answer | 1,873.24 | 147.49 |
| Output tokens/sec | 45.95 | 35.66 |
| Seconds/answer | 40.77 | 4.14 |

The original GPU-only cost estimate was US$3.61–7.22 at the [RunPod A40 rate](https://www.runpod.io/gpu-models/a40) of US$0.59/hour checked on 18 December 2026.

Store new outputs under `artifacts/reasoning-foundry/tax-law-pilot-2/` in dated run directories such as `YYYYMMDD-t3-cases-001`, `YYYYMMDD-t4-export-001`, and `YYYYMMDD-t5-finetune-001`. Apply the repository’s private-artifact handling to the new root when creating the runs. [Artifact policy](../../../artifacts/README.md)

## Prior evidence

Pilot 1 provides the private-use history, training throughput and [generated answer lengths](../pilot-1/training_plan.md#t5-local-full-result). [Approval record](../pilot-1/training_plan.md#t4--training-data-qualification-and-export) · [GPU throughput](../../../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/pilot/pilot_results.json)
