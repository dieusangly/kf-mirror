# Tax Law — Pilot 2 training plan

## Status

| Stage | Status | Evidence or next action |
| --- | --- | --- |
| T1 · Sources | Ready | Expand the official-source scope and verify case coverage for the five sujets. [Next action](#next-action) |
| T2 · Case briefs | Pending | Prepare release and reserve briefs from the T1 coverage matrix. |
| T3 · Draft and review | Pending | Draft and independently review cases from the T2 briefs. |
| T4 · Qualify and export | Pending | Qualify reviewed cases and export the three splits. The [split exporter](../scripts/export_tax_law_dataset.py) is ready. |
| T5 · Fine-tune and evaluate | Pending | Check the RunPod training tools against the released splits before running the first trial. |

## Next action

**T1 · Sources** — Suggested model **GPT-6.3 Astra**, with **High** reasoning effort if available, otherwise **Medium**. [Model and reasoning guidance](https://learn.chatgpt.com/docs/models#pick-a-reasoning-effort)

**Copyable prompt**

```text
Read doc/tax-law-pilot-2-training-plan.md and complete T1 only.
Apply the T1 source selection and coverage gate, expanding the official sources beyond Pilot 1 for each sujet.
Save the versioned source register, per-sujet coverage matrix and any remaining gaps under artifacts/reasoning-foundry/tax-law-pilot-2/ in a dated T1 directory.
Update Status with the T1 evidence. If the gate passes, replace Next action with the prompt and suggested settings for T2. Leave case briefs and case drafting for T2 and T3.
```

At each handoff, update Status and, once the stage passes, replace Next action with the next prompt and suggested settings. Keep the settings in the handoff only.

## Objective

Fine-tune a fresh Qwen3.5-9B LoRA adapter on **300 new, qualified cases**. Use **75 new validation cases** to choose the learning rate and checkpoint, then compare the chosen adapter with the base model on **100 new sealed test cases**. Create all cases and reference answers for this run from the selected sources and synthetic French dossiers.

## Case targets

| Sujet | Training | Validation | Test | Release total | Reserve |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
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
- Use `validation` in split metadata, metrics and filenames. Translate it to `dev` only at an existing consumer interface that requires it. [Legacy split check](../src/knowledge_foundry/applications/contributors/case_edition.py)

| Difficulty | What the case requires |
| --- | --- |
| **Facile** | Apply an explicit rule to a few clearly stated facts. |
| **Moyen** | Combine linked conditions, handle an explicit exception, or work through a date or calculation. |
| **Difficile** | Combine several explicit rules, documents, or periods in a longer verifiable solution. |

## Rights confirmation

**Owner confirmation, 17 December 2026.** The project owner confirms that Pilot 2 has the rights required for the planned private internal workflow from T1 to T5. This covers admitted sources, preparation and review of cases, answers and explanations, dataset qualification and export, fine-tuning, evaluation, and internal use of the Qwen3.5-9B adapter. The owner also confirms the right to upload the qualified `train.jsonl` and `validation.jsonl` to a private RunPod workspace and authorizes GPU rental for the planned T5 trials within the documented budget.

Keep `test.jsonl` and the test review materials in the sealed evaluation workspace. Record the RunPod region, GPU configuration, and actual cost in the run record.

This standing approval covers all stages within the documented scope. Reuse it across T1–T5 and seek new authorization only if the material, terms, intended use, or spend goes beyond that scope. Record the confirmation hash at export and retain the source licences, publisher attribution, edition dates, URIs, and checksums. [LEGI dataset and licence](https://www.data.gouv.fr/datasets/legi-codes-lois-et-reglements-consolides)

## Dataset preparation (T1–T4)

### T1 source selection

- Record the batch reference date. Expand each of the five sujets beyond [Pilot 1's source scope](tax-law-pilot-1-training-plan.md#35-reference-date-and-source-scope), covering additional substantive rules, applications and exceptions. Start with official, versioned statutes and regulations. Add dated BOFiP or other official guidance where relevant, and identify its authority separately.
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
- Log training loss by step and epoch. Before training and after each epoch, record validation loss and exact next-token accuracy on the reference answer tokens. Generate answers for the same 75 validation cases with the base and each checkpoint. Choose the checkpoint with the best mean legal rubric score, using validation loss as a secondary signal.
- Freeze the chosen checkpoint and generation settings before opening the test inputs. Compare the base and adapter on the same 100 test cases using the same evidence, decoding settings, and output cap. Grade blind and report the paired mean score out of 4, full passes, critical errors, and responses that hit the cap, overall and by sujet.

Use the same rubric for validation and test. Award one point each for the supported conclusion, application to decisive facts, faithful citation of the applicable source, and correct handling of missing evidence or limits. A full pass requires all four points and no critical error. Count any unsupported tax conclusion or citation to a text that contradicts the answer as a critical error.

## Time, cost, and artifact paths

With 300 rows averaging 1,600–2,000 rendered tokens and three epochs, one trial processes **1.44–1.80 million training tokens**. Allow **90–150 minutes for training** at an estimated 200–270 tokens/s and **135–225 minutes of pod time** including setup, smoke testing, validation loss, and checkpoint saving. At the previous planning rate of US$0.60/hour, this is **US$1.35–2.25 per trial**. Re-estimate with measured T4 row lengths and a dated regional quote, and confirm any increase beyond the existing US$2.40 total GPU budget before T5. [RunPod A40 pricing](https://www.runpod.io/gpu-models/a40)

Budget storage, case preparation and review, and evaluation separately. At the planning estimate of eight CPU minutes per answer, allow **about ten hours** for the validation baseline, **up to 30 hours** for checkpoint validation per trial, and **about 27 hours** for 200 final test answers, plus grading. Measure case preparation and review time and the first batch’s qualification rate before estimating the remaining work.

Store new outputs under `artifacts/reasoning-foundry/tax-law-pilot-2/` in dated run directories such as `YYYYMMDD-t3-cases-001`, `YYYYMMDD-t4-export-001`, and `YYYYMMDD-t5-finetune-001`. Apply the repository’s private-artifact handling to the new root when creating the runs. [Artifact policy](../artifacts/README.md)

## Prior evidence

Pilot 1's approval record documents the history of the private-use scope. Its training and inference measurements provide the starting estimates above. [Approval record](tax-law-pilot-1-training-plan.md#t4--training-data-qualification-and-export) · [GPU throughput](../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/pilot/pilot_results.json) · [CPU inference timings](../artifacts/reasoning-foundry/tax-law/20261216-t5-comparison-001/generation-receipt.json)
