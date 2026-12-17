# Tax Law — Pilot 2 training plan

## Status

| Stage | Status | Evidence or next action |
| --- | --- | --- |
| T1 · Sources | Ready | Select and pin the source editions for the five sujets. [Next action](#next-action) |
| T2 · Case briefs | Pending | Plan case slots and prepare briefs from the T1 source register. |
| T3 · Draft and review | Pending | Draft and independently review cases from the T2 briefs. |
| T4 · Qualify and export | Pending | Qualify reviewed cases and export the three splits. The [split exporter](../scripts/export_tax_law_dataset.py) is ready. |
| T5 · Fine-tune and evaluate | Pending | Check the RunPod training tools against the released splits before running the first trial. |

## Next action

**T1 · Sources** — Suggested model **GPT-6.3 Astra**, with **High** reasoning effort if available, otherwise **Medium**. [Model and reasoning guidance](https://learn.chatgpt.com/docs/models#pick-a-reasoning-effort)

**Copyable prompt**

```text
Read doc/tax-law-pilot-2-training-plan.md and complete T1 only.
Choose a reference date and select the best supporting official sources for each of the five sujets. Verify the applicable editions, the decisive cross-references, and coverage for the planned case families and levels.
Save the versioned source register and a short coverage note for each sujet under artifacts/reasoning-foundry/tax-law-pilot-2/ in a dated T1 directory. Record any coverage gaps and verify source attribution and passage locators.
Update Status with the T1 evidence and replace Next action with the prompt and suggested settings for the next stage. Leave case briefs and case drafting for T2 and T3.
```

At each handoff, update the status table and replace the prompt and suggested settings. Keep the settings in this handoff only.

## Objective

Fine-tune a fresh Qwen3.5-9B LoRA adapter on **120 new, qualified cases**. Use **30 new validation cases** to choose the learning rate and checkpoint, then compare the chosen adapter with the base model on **30 new sealed test cases**. Create all cases and reference answers for this run from the selected sources and synthetic French dossiers.

## Case targets

| Sujet | Training | Validation | Test | Total |
| --- | ---: | ---: | ---: | ---: |
| Régime mère-fille | 24 | 6 | 6 | 36 |
| Déductibilité des charges | 24 | 6 | 6 | 36 |
| Déficits fiscaux | 24 | 6 | 6 | 36 |
| TVA — droit à déduction | 24 | 6 | 6 | 36 |
| Procédures fiscales | 24 | 6 | 6 | 36 |
| **Total** | **120** | **30** | **30** | **180** |

| Split per sujet | Facile | Moyen | Difficile | Case families |
| --- | ---: | ---: | ---: | --- |
| Training | 7 | 12 | 5 | 19 base cases and 5 variants |
| Validation | 1 | 3 | 2 | 6 independent base cases |
| Test | 1 | 3 | 2 | 6 independent base cases |

- Classify case briefs as **Sujet → Tâche → Cas**. Reuse task definitions that fit the selected sources. Define any missing task in its brief. Vary rule application, calculations or dates, error correction, boundary conditions, and insufficient evidence where the sources support them.
- Use five variants of distinct training base cases per sujet. Across the five sujets, this gives 25 controlled changes and 95 distinct training base cases. Each variant changes a decisive fact such as a date, amount, or missing document. Assign families to splits before drafting and keep related cases, including near-duplicates and variants, together. Use independent base cases for validation and test.
- Use `validation` in split metadata, metrics and filenames. Translate it to `dev` only at an existing consumer interface that requires it. [Legacy split check](../src/knowledge_foundry/applications/contributors/case_edition.py)

| Difficulty | What the case requires |
| --- | --- |
| **Facile** | Apply an explicit rule to a few clearly stated facts. |
| **Moyen** | Combine linked conditions, handle an explicit exception, or work through a date or calculation. |
| **Difficile** | Combine several explicit rules, documents, or periods in a longer verifiable solution. |

Justify the level in the brief. Vary the reasoning and outcomes within each sujet, using the table quotas for splits, levels, and families.

## Rights confirmation

**Owner confirmation, 17 December 2026.** The project owner confirms that Pilot 2 has the rights required for the planned private internal workflow from T1 to T5. This covers admitted sources, preparation and review of cases, answers and explanations, dataset qualification and export, fine-tuning, evaluation, and internal use of the Qwen3.5-9B adapter. The owner also confirms the right to upload the qualified `train.jsonl` and `validation.jsonl` to a private RunPod workspace and authorizes GPU rental for the planned T5 trials within the documented budget.

Keep `test.jsonl` and the test review materials in the sealed evaluation workspace. Record the RunPod region, GPU configuration, and actual cost in the run record.

This standing approval covers all stages within the documented scope. Reuse it across T1–T5 and seek new authorization only if the material, terms, intended use, or spend goes beyond that scope. Record the confirmation hash at export and retain the source licences, publisher attribution, edition dates, URIs, and checksums. [LEGI dataset and licence](https://www.data.gouv.fr/datasets/legi-codes-lois-et-reglements-consolides)

## T1–T5

| Stage | Work and completion check |
| --- | --- |
| **T1 · Sources** | Select and pin the source editions and record the coverage of each sujet. |
| **T2 · Case briefs** | Start with each sujet's case slots. For each slot, choose a task within that sujet and prepare the brief. Prepare eight reserve briefs per sujet. |
| **T3 · Draft and review** | Draft the question, facts, answer, and source-linked explanation. Independently solve the case from the facts and sources before revealing the draft answer. Accept the exact reviewed versions, correct and review again, or replace the case. Keep sealed test material separate. |
| **T4 · Qualify and export** | Verify exact versions, accepted reviews, the shared rights reference, split isolation, duplicates, token lengths, and format. |
| **T5 · Fine-tune and evaluate** | Prepare the RunPod trainer and runbook, smoke-test, train, select on validation, and run a blinded paired test. |

### T1 source selection

- Record the batch reference date. Start with official, versioned statutes and regulations. Add dated official guidance when it helps verify an answer, and identify its authority separately.
- Select only the texts needed to support the intended tasks, including any decisive cross-reference or transitional rule. Record the publisher and authority, official URI, edition and effective dates, original file hash, passage locators, and reuse conditions. Use the edition applicable to each case's facts.
- In the source register and per-sujet coverage notes, show that the sources support enough distinct case families and allow an independent check of the expected conclusions.

### T2 briefs and T3 review

T2 produces one short brief per planned case. Record the sujet and task, case ID, split, difficulty and rationale, family and base/variant link, applicable source passages, synthetic fact outline, and intended outcome. For a variant, identify the decisive fact to change. The brief is the input to T3, which writes the complete dossier, question, answer, and explanation.

Use questions whose answers follow from the applicable texts and the stated facts. Give the independent review only the case facts, question, and permitted sources until the independent answer is recorded. If the answer still depends on a disputed interpretation or an unresolved source gap, replace the case with a reserve brief in the same slot.

### T4 release checks

1. Run **T3 review, then T4 qualification** for each batch. Count cases in a ledger by sujet, split, difficulty, family, and qualification status. A case fills a slot once both stages pass.
2. Fill open slots by sujet, split, and difficulty through another T3–T4 pass. Use reserve briefs first and add more cleared briefs if needed.
3. Freeze and publish only when the checks confirm **180 distinct qualified cases, all table quotas met, zero cross-split family overlap, and zero unresolved rights or review holds among the released cases**. Keep extra qualified cases in reserve. Publish the exact-version manifest, frozen split, coverage, eligibility ledger, and file checksums with the JSONL.
4. Record source and case versions, independent review and rights decisions, split and family, and the training checkpoint and format. Omit execution identities, generation model and effort, and session details from configurations, records, manifests, reports, and dataset text. Verify the approved packets and exported files against this rule. Keep sealed test material under separate access controls.

| File | Rows | Access and use |
| --- | ---: | --- |
| `train.jsonl` | 120 | One reviewed example per case for weight updates |
| `validation.jsonl` | 30 | One reviewed example per case for metrics and checkpoint selection |
| `test.jsonl` | 30 | Sealed evaluator data. The runner receives the question, facts, and permitted evidence. The evaluator keeps the reference answer and rubric. |

Each JSONL row has one `user` message in `prompt` with the question, facts, and permitted passages, and one `assistant` message in `completion` with the reviewed answer and source-linked explanation. Render with the pinned tokenizer and template using `enable_thinking=False`. Check that the rendered prompt is a token prefix, the full answer and `<|im_end|>` are present, and the length fits the 32,768-token export screen. Record token lengths and verify the actual runtime limit during the smoke test before training. If a row is too long, review a shorter evidence selection that preserves the decisive material or replace the case.

### Split export

Export each split from its own approved qualification packet. Use its recorded digest from the qualification ledger and the shared frozen metadata. Set `QWEN_FILES` to the directory containing `tokenizer.json` and `chat_template.jinja` from the pinned checkpoint below. Run the test export within the sealed evaluation workspace. [Split exporter](../scripts/export_tax_law_dataset.py)

```sh
PYTHONPATH=src .venv/bin/python -B scripts/export_tax_law_dataset.py export \
  --packet "$PACKET" --packet-sha256 "$PACKET_SHA256" \
  --frozen-split "$FROZEN_SPLIT" --qwen-files "$QWEN_FILES" --output "$OUTPUT"
```

- The frozen metadata has a `cases` list with `case` (`id@version`), `case_sha256`, `dossier_sha256`, `group`, `split`, and `variant_of` (base case version or `null`). Compute the hashes with `stable_hash(case)` and `duplicate_key(case)`. The file covers all splits and contains metadata only.
- The packet has `split`, `frozen_split_sha256`, and a `cases` list for that split. Each entry has the `case`, `answer`, `explanation`, `excerpts` keyed by passage version, `editions` keyed by source version, and `open_holds: []`. The excerpt entries provide `source` and `excerpt` and the edition entries provide `edition`. The `review` has `decision: accepted` and `independent: true`. The `rights` entry has `decision: cleared` and the hash of the shared owner confirmation as `evidence_sha256`. Both decisions carry `targets` from `pin_records` for the exact case, answer, and explanation.

## T5 training and evaluation

**Before starting RunPod training**, review and adapt the [training script](../scripts/runpod-training/train.py), [runbook](../scripts/runpod-training/README.md), and [run record template](../scripts/runpod-training/run-details-example.txt) in `scripts/runpod-training/` as needed. The current trainer pins an earlier export and runs one epoch without validation. Verify that the updated path accepts the T4 `train.jsonl` and `validation.jsonl` with their release hashes, uses only the training split for updates, records validation metrics, saves checkpoints by epoch, and supports the documented learning rates. Verify the input and label checks locally before the GPU smoke test.

- Use `Qwen/Qwen3.5-9B` revision `c202236235762e1c871ad0ccb60c8ee5ba337b9a` for training and the base comparison. Use BF16 LoRA on one A40 (48 GB). Pin the tokenizer, template, trainer, runtime and hardware settings.
- Smoke-test representative short and long rows with packing off. Apply the chat template once. Inspect decoded labels so the prompt, assistant header, empty thinking block, trailing separator and padding are masked with `-100`, and the entire answer and its end token are scored. Check finite loss, an adapter weight update, memory fit, and throughput. Save and reload the adapter and verify termination.
- Train at **`5e-5`** for up to **three epochs**, saving each epoch. An optional second trial at **`1e-4`** can test whether larger updates help if the first trial learns slowly. Decide from validation before opening the test split and record the reason. If run, start from the same base with the same data order, batch size, seed, and schedule.
- Log training loss by step and epoch. Before training and after each epoch, record validation loss and exact next-token accuracy on the reference answer tokens. Generate answers for the same 30 validation cases with the base and each checkpoint. Choose the checkpoint with the best mean legal rubric score, using validation loss as a secondary signal.
- Freeze the chosen checkpoint and generation settings before opening the test inputs. Compare the base and adapter on the same 30 cases using the same evidence, decoding settings, and output cap. Grade blind and report the paired mean score out of 4, full passes, critical errors, and responses that hit the cap.

Use the same rubric for validation and test. Award one point each for the supported conclusion, application to decisive facts, faithful citation of the applicable source, and correct handling of missing evidence or limits. A full pass requires all four points and no critical error. Count any unsupported tax conclusion or citation to a text that contradicts the answer as a critical error.

## Time, cost, and artifact paths

With 120 rows averaging 1,600–2,000 rendered tokens and three epochs, one trial processes **0.58–0.72 million tokens**. Allow **35–60 minutes for training** at an estimated 200–270 tokens/s and **75–120 minutes of pod time** including setup, smoke testing, validation loss, and checkpoint saving. Budget **US$0.75–1.20 per trial** and **up to US$2.40 for two trials**. Re-estimate with measured T4 row lengths and a dated regional quote. [RunPod A40 pricing](https://www.runpod.io/gpu-models/a40)

Budget storage, case preparation and review, and evaluation separately. At the planning estimate of eight CPU minutes per answer, allow **about four hours** for the validation baseline, **up to 12 hours** for checkpoint validation per trial, and **about eight hours** for 60 final test answers, plus grading. Measure case preparation and review time and the first batch’s qualification rate before estimating the remaining work.

Store new outputs under `artifacts/reasoning-foundry/tax-law-pilot-2/` in dated run directories such as `YYYYMMDD-t3-cases-001`, `YYYYMMDD-t4-export-001`, and `YYYYMMDD-t5-finetune-001`. Apply the repository’s private-artifact handling to the new root when creating the runs. [Artifact policy](../artifacts/README.md)

## Prior evidence

Pilot 1's approval record documents the history of the private-use scope. Its training and inference measurements provide the starting estimates above. [Approval record](tax-law-pilot-1-training-plan.md#t4--training-data-qualification-and-export) · [GPU throughput](../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/pilot/pilot_results.json) · [CPU inference timings](../artifacts/reasoning-foundry/tax-law/20261216-t5-comparison-001/generation-receipt.json)
