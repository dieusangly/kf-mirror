# Local artifacts

These folders hold local pipeline runs, reasoning evaluations, application data and caches. For commands and run procedures, see the [project guides](../doc/README.md).

For each GPU rental or hosted session, copy the [run details template](../scripts/gpu-training/run-details-example.txt) to `run-details.txt` in the private download directory, alongside the results. Keep sealed records with their sealed returns. Use a fresh directory for each new rental or session, including retries.

The owner confirmed that all five December 2026 rentals for Tax Law Pilots 1–3 ran in Europe. Missing region information never blocks a run.

| Folder | Contents |
| --- | --- |
| `ingested/` | Original source documents stored by content hash, immutable ingestion snapshots and the ingestion report. |
| `20261027-unstructured-aml-cft-01/` | Outputs from the Unstructured fast and high-resolution parsing runs, with source reviews and benchmark comparisons. |
| `20261028-docling-aml-cft-01/` | The Docling pilot’s accepted structural chunks, semantic clusters, claims, summaries, graphs, review evidence and retrieval evaluation. |
| `aml-cft-reasoning-pilot/` | Pilot datasets, engine setup, formalized rules, reasoning results and reviews for the synthetic and source-backed cases. |
| `aml-cft-reasoning-assistant/` | Cached embeddings for the assistant’s scenario search. |
| `aml-cft-reasoning-assistant-evaluation/` | Bilingual evaluation questions and reference answers, live assistant responses, review findings and scores. |
| `reasoning-foundry/tax-law/` | Pilot 1 sources, reviewed cases, training export and sealed benchmark. See the [artifact index](reasoning-foundry/tax-law/README.md) and [Pilot 1 handoff](../doc/tax-law-pilot-1-training-plan.md#active-next-session-handoff). |
| `reasoning-foundry/tax-law-pilot-2/` | Pilot 2 sources, reviewed cases, qualified datasets, training checkpoints, validation selection, sealed test evaluation and the Foundry account and contribution database (`foundry.sqlite3`). See the [Pilot 2 training plan](../doc/tax-law-pilot-2-training-plan.md). |
| `reasoning-foundry/tax-law-pilot-3/` | Private source imports, reviewed cases, qualified exports, frozen RunPod packages, checkpoints and evaluation records. Keep all `sealed-evaluation/` directories restricted to the evaluator. [Pilot 3 results and replay](../doc/tax-law-pilot-3-training-plan.md#t5--sealed-evaluation) |
| `reasoning-foundry/tax-law-pilot-4/` | Trial D inputs, frozen packages, checkpoints, rental records and evaluation evidence. Keep test preparation, returns and grading materials with the evaluator. [Pilot 4 results and replay](../doc/tax-law-pilot-4-training-plan.md#t5-test-results) |
| `db/` | The Corpus LCB-FT SQLite store for accounts and contributions (`corpus-lcb-ft.sqlite3`) and the destination for PostgreSQL backups. |
| `cache/` | Cached PDF source-verification results. |
| `embeddings-and-token-counts/` | Shared caches of embedding vectors and model request token counts. |
| `summary-cache/` | Embeddings, token counts and model responses reused by summary generation. |
