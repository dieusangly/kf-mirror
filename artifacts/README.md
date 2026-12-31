# Local artifacts

Only this index is tracked. Store local evidence separately from [experiment code](../pilots/README.md) and [operating procedures](../doc/README.md). Preserve source bytes, access restrictions, receipts and original run paths when restoring a checkout. Some manifests contain absolute paths.

## Application data and caches

| Folder | Contents |
| --- | --- |
| `db/` | `corpus-lcb-ft.sqlite3` and `foundry.sqlite3` hold separate accounts and contributions. See the [PostgreSQL backup procedure](../doc/knowledge-engineering/pipeline.md#back-up-results-and-postgresql) for snapshots, conversations and feedback. |
| `assistant/aml-cft/embeddings/` | Scenario search embeddings for the Assistant. |
| `cache/semantic/` | Shared `embeddings/` and `request-counts/` for document processing and retrieval. |
| `cache/summaries/` | Embeddings, token counts and model responses reused by summary generation. |
| `cache/pdf-source-verification/` | PDF source-verification results. |

When restoring an older checkout, move the contents of `embeddings-and-token-counts/`
to `cache/semantic/`, `summary-cache/` to `cache/summaries/` and
`aml-cft-reasoning-assistant/` to `assistant/aml-cft/` before running paid commands.
These paths are relative to `artifacts/`. Preserve newer cache entries and verify
the copies before retiring the originals.

Keep one writable Foundry database in `db/`. The [launcher](../apps/reasoning_foundry/README.md) recognizes both historical Tax Law locations, including old `--store` arguments. Stop writers and verify a SQLite backup before moving an older installation. Keep the local model runtime in `.cache/tax-law/` outside this tree.

## Retained runs

The document workflow creates `artifacts/<run-id>/`. Preserve the dated runs and accepted packages below in place. A fresh experiment requires a fresh output directory.

| Folder | Contents |
| --- | --- |
| `ingested/` | Original source documents stored by content hash, immutable ingestion snapshots and the ingestion report. |
| `20261027-unstructured-aml-cft-01/` | Outputs from the Unstructured fast and high-resolution parsing runs, with source reviews and benchmark comparisons. |
| `20261028-docling-aml-cft-01/` | The Docling pilot’s accepted structural chunks, semantic clusters, claims, summaries, graphs, review evidence and retrieval evaluation. |
| `aml-cft-reasoning-pilot/` | Pilot datasets, engine setup, formalized rules, reasoning results and reviews for the synthetic and source-backed cases. |
| `aml-cft-reasoning-assistant-evaluation/` | Bilingual evaluation questions and reference answers, live assistant responses, review findings and scores. |
| `reasoning-foundry/tax-law/` | Pilot 1 sources, reviewed cases, training export and sealed benchmark. See the [artifact index](reasoning-foundry/tax-law/README.md) and [Pilot 1 handoff](../pilots/tax-law/pilot-1/training_plan.md#active-next-session-handoff). |
| `reasoning-foundry/tax-law-pilot-2/` | Pilot 2 sources, reviewed cases, qualified datasets, training checkpoints, validation selection and sealed test evaluation. See the [Pilot 2 training plan](../pilots/tax-law/pilot-2/training_plan.md). |
| `reasoning-foundry/tax-law-pilot-3/` | Private source imports, reviewed cases, qualified exports, frozen RunPod packages, checkpoints and evaluation records. Keep all `sealed-evaluation/` directories restricted to the evaluator. [Pilot 3 results and replay](../pilots/tax-law/pilot-3/training_plan.md#t5--sealed-evaluation) |
| `reasoning-foundry/tax-law-pilot-4/` | Trial D inputs, frozen packages, checkpoints, rental records and evaluation evidence. Keep test preparation, returns and grading materials with the evaluator. [Pilot 4 results and replay](../pilots/tax-law/pilot-4/training_plan.md#t5-test-results) |

## GPU rentals

For each GPU rental or hosted session, copy the [run details template](../pilots/tax-law/run-details-example.txt) to `run-details.txt` in the private download directory, alongside the results. Keep sealed records with their sealed returns. Use a fresh directory for each new rental or session, including retries.

The owner confirmed that all five December 2026 rentals for Tax Law Pilots 1–3 ran in Europe. Missing region information never blocks a run.

## Archives

- `archive/ontology/` holds the ontology archive, its manifest and checksum file. Verify the pair from that directory with `sha256sum -c ontology-work-20261113.sha256`.
- `archive/reasoning-foundry/` preserves retired material. The [architecture audit](../doc/validation/regression-baseline.md#architecture-audit-records) identifies the earlier migration evidence.
- `repository-migration-20261231/` is the private local recovery copy for this reorganization. It contains original paths, checksums, database backups and verification reports. Keep it outside shared or solver workspaces.
