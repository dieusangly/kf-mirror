# Commands

Run commands from the repository root. Start with the guide for the task to
check its inputs, review requirements and output directory.

| Location | Commands and procedures |
| --- | --- |
| [knowledge_engineering](knowledge_engineering/) | [Ingest, parse, chunk, review, generate claims and summaries, and render graphs](../doc/knowledge-engineering/pipeline.md) |
| [retrieval](retrieval/) | [Index, publish and query corpus snapshots](../doc/knowledge-engineering/pipeline.md#7-rebuild-the-postgresql-search-projection) |
| [reasoning](reasoning/) | [Replay accepted cases](../doc/validation/regression-baseline.md) and [export the consultation catalog](../apps/reasoning_foundry/README.md) |
| [evaluation](evaluation/) | [Validate artifact examples](evaluation/validate_artifact_examples.py) · [Check document runs, retrieval and Assistant inputs](../pilots/README.md#amlcft) |
| [training](training/) | [Reproduce the Tax Law export and compare models locally](../pilots/tax-law/pilot-1/training_plan.md) |

[workflow.py](workflow.py) coordinates the document pipeline. The
[training command](training/export_tax_law_dataset.py) loads the
[original exporter](export_tax_law_dataset.py) because Pilot 2 verifies its
exact path and SHA-256 before replay. For GPU work, use the
[pilot runbooks](../pilots/README.md#french-tax-law).
