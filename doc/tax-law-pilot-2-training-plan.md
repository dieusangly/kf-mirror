# Tax Law — Pilot 2 training plan

Fine-tune a fresh Qwen3.5-9B LoRA adapter on **120 newly authored and qualified cases**. Use **30 new validation cases** to choose the learning rate and checkpoint, then compare the chosen adapter with the base model on **30 new sealed test cases**. Use the same five sujets and reuse admitted sources and task definitions where their scope and rights still apply. Codex authors all 180 cases from new briefs. [Pilot 1 procedure and evidence](tax-law-pilot-1-training-plan.md)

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

- Cover several source-backed tasks per sujet. Vary the operation and outcome across the cases, including rule application, calculation or dates where relevant, correction of an error, a boundary condition, and insufficient evidence. Use synthetic French dossiers and pin the applicable legal edition. Record why each case is Facile, Moyen, or Difficile. [Difficulty and scope](tax-law-pilot-1-training-plan.md#32-difficulty)
- Make each variant change a decisive fact such as a date, amount, or missing document. Assign families to splits before drafting and keep related cases, including near-duplicates and variants, in the same split. Distribute task types across the splits using different case families. [Case and variant rules](tax-law-pilot-1-training-plan.md#4-dataset-design)
- Use **validation** in docs, metrics, and filenames. Map it to the existing `dev` label where an rf-2 consumer expects it. [Existing split check](../scripts/export_tax_law_pilot.py)

## T1–T5 and Codex session settings

| Stage | Work and completion check | Codex model and reasoning |
| --- | --- | --- |
| **T1 · Sources and rights** | Confirm the five-sujet scope and document the permitted use of the source editions and Codex outputs before case generation. | **GPT-6.3 Astra · High** |
| **T2 · Tasks and briefs** | Screen exact task versions against the expert referral queue. Assign approved briefs by sujet, split, difficulty, and family. Prepare eight reserve briefs per sujet. | **GPT-6.3 Astra · High** |
| **T3 · Author and review** | Draft the question, facts, answer, and source-linked explanation. In a separate Codex session, solve the case from the facts and original sources before opening the draft answer. Review the exact version, correct and re-review if needed, and keep test material in separate author and reviewer sessions. | **GPT-6.2 Sol · Medium** for straightforward authoring. **GPT-6.3 Astra · High** for difficult cases and independent review. |
| **T4 · Qualify and export** | Check accepted reviews, rights, referrals, exact version pins, split isolation, duplicates, token lengths, and JSONL format. Apply the release checks below. | **GPT-6.2 Sol · High** |
| **T5 · Fine-tune and evaluate** | Run the smoke test, train, record metrics, select on validation, and run a blinded paired test. | **GPT-6.2 Sol · High** for training operations. **GPT-6.3 Astra · High** in a separate session for blinded legal grading. |

Record the actual model and effort for each session. Use Astra at Extra High for a difficult evidence reconciliation when needed. Refer unresolved legal interpretation to a qualified French tax expert. [Pilot 1 operating protocol](tax-law-pilot-1-training-plan.md#7-operating-protocol-acceptance-and-adaptive-handoff) · [OpenAI model selection guidance](https://learn.chatgpt.com/docs/model-selection)

### Rights and expert clearance

1. **Before generation**, record the applicable Codex account agreement and the owner’s approval for using the generated cases, answers, and explanations to fine-tune Qwen3.5-9B for private internal use. The Pilot 1 approval carries forward where the provider terms, source rights, and private purpose match. Resolve any uncertainty about that coverage before assigning affected briefs. Keep dated evidence in the batch manifest. [Pilot 1 owner approval](tax-law-pilot-1-training-plan.md#t4--training-data-qualification-and-export) · [OpenAI Services Agreement](https://openai.com/policies/services-agreement/) · [OpenAI Europe Terms of Use](https://openai.com/policies/eu-terms-of-use/)
2. Record the licence, publisher attribution, edition date, URI, and hash for each source. Check permissions for any expert-supplied contribution before using it. Clear expert referrals against the exact task version before authoring and check again at T4. Resolve a hold or fill the same slot from a cleared brief. [Official LEGI licence](https://www.data.gouv.fr/datasets/legi-codes-lois-et-reglements-consolides) · [Pilot 1 qualification and hold evidence](tax-law-pilot-1-training-plan.md#t4-export-gate)
3. Before uploading any dataset to a cloud GPU, obtain the separate authorization for transfer, region, compute, and spend. Keep test answers and review material with the evaluator. [Cloud procedure and approval](tax-law-pilot-1-training-plan.md#50-training-environment-and-budget)

### T4 release checks

1. Run **T3 review, then T4 qualification** for each batch. Count cases in a ledger by sujet, split, difficulty, family, and qualification status. A case fills a slot once both stages pass.
2. Fill open slots through another T3–T4 pass. For example, if the qualified counts are 106 training, 27 validation, and 27 test, repair or replace 14 training, 3 validation, and 3 test cases in the specific missing sujet and difficulty slots. Use reserve briefs first and add more cleared briefs if needed.
3. Freeze and publish only when the checks confirm **180 distinct qualified cases, all table quotas met, zero cross-split family overlap, and zero unresolved rights, review, or expert holds among the released cases**. Keep extra qualified cases in reserve. Publish the exact-version manifest, frozen split, coverage, eligibility ledger, and file checksums with the JSONL.

| File | Rows | Access and use |
| --- | ---: | --- |
| `train.jsonl` | 120 | One reviewed example per case for weight updates |
| `validation.jsonl` | 30 | One reviewed example per case for metrics and checkpoint selection |
| `test.jsonl` | 30 | Sealed evaluator data. The runner receives the question, facts, and permitted evidence. The evaluator keeps the reference answer and rubric. |

Use the Qwen prompt/completion format for training and validation. Render with the pinned tokenizer, verify the full answer and chat terminator, and record token lengths. If a sequence exceeds the supported limit, review a shorter evidence selection that preserves the decisive material or replace the case. [Qwen format and trainer checks](tax-law-pilot-1-training-plan.md#student-sft-contract)

## T5 training and evaluation

- Start from the pinned base checkpoint. Use BF16 LoRA on one A40 (48 GB) and smoke-test representative short and long examples. Start at **`5e-5`** for up to **three epochs**, saving each epoch. To compare learning rates, run a second trial at **`1e-4`** from the same base with the same data order, batch size, seed, and schedule. [Pilot 1 training evidence](tax-law-pilot-1-training-plan.md#t5-pilot-gate)
- Log training loss by step and epoch. Record validation loss and exact next-token accuracy on the reference answer tokens before training and after each epoch. Generate answers for the same 30 validation cases at each checkpoint. Choose the checkpoint with the best mean legal rubric score, using validation loss as a secondary signal.
- Freeze the chosen checkpoint and generation settings before opening the test inputs. Compare the base and adapter on the same 30 cases using the same evidence, decoding settings, and output cap. Grade blind and report the paired mean score out of 4, full passes, critical errors, and responses that hit the cap. [Independent evaluation and rubric](tax-law-pilot-1-training-plan.md#52-independent-evaluation)

## Time, cost, and artifact paths

With 120 rows averaging 1,600–2,000 rendered tokens and three epochs, one trial processes **0.58–0.72 million tokens**. Budget **35–60 minutes for training** at 200–270 tokens/s, based on the Pilot 1 throughput of 269 tokens/s. At the listed Secure Cloud A40 rate of **US$0.59/hour**, allow **75–120 minutes of pod time and US$0.75–1.20 of GPU rental** for one trial, including setup, smoke testing, validation loss, and checkpoint saving. Budget **US$1.50–2.40** for two trials. Re-estimate with measured T4 row lengths and a dated regional quote. [Pilot 1 metrics](../artifacts/reasoning-foundry/tax-law/20261215-t5-finetune-001/pilot/pilot_results.json) · [Runpod A40 pricing](https://www.runpod.io/gpu-models/a40)

Budget storage, Codex authoring and review, and generated-answer evaluation separately. On the Pilot 1 CPU setup, the completed 2,048-token run averaged about 8 minutes per answer. At that pace, allow **about 12 hours** for 90 validation answers per learning rate and **about 8 hours** for 60 final test answers, plus grading. Measure authoring time, Codex usage, and the share of cases that qualify in the first batch before estimating the rest of the case work. [Pilot 1 generation receipt](../artifacts/reasoning-foundry/tax-law/20261216-t5-comparison-001/generation-receipt.json)

Store new outputs under `artifacts/reasoning-foundry/tax-law-pilot-2/` in dated run directories such as `YYYYMMDD-t3-cases-001`, `YYYYMMDD-t4-export-001`, and `YYYYMMDD-t5-finetune-001`. Apply the repository’s private-artifact handling to the new root when creating the runs. [Artifact policy](../artifacts/README.md)
